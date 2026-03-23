from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.audit.services import log_event
from apps.common.mixins import TenantContextMixin
from apps.tenants.models import RoleChoices

from .models import (
    Approval,
    ApprovalActionChoices,
    BADocument,
    BADocumentVersion,
    DocumentStatusChoices,
    WizardSession,
    WizardStatusChoices,
)
from .serializers import (
    ApprovalSerializer,
    BADocumentSerializer,
    BADocumentVersionSerializer,
    WizardSessionSerializer,
)
from .services import (
    build_ai_suggestion,
    build_wizard_draft_content,
    get_questions_for_type,
    normalize_document_content,
    render_document_pdf,
    validate_required_content,
)


class BADocumentViewSet(TenantContextMixin, viewsets.ModelViewSet):
    serializer_class = BADocumentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        tenant = self.get_request_tenant(self.request)
        return BADocument.objects.filter(tenant=tenant).select_related("created_by", "approved_by", "tenant", "template")

    def perform_create(self, serializer):
        tenant = self.get_request_tenant(self.request)
        membership = self.request.membership
        if membership.role not in (RoleChoices.ADMIN, RoleChoices.AUTHOR):
            raise PermissionDenied("Keine Berechtigung zum Erstellen.")

        content_raw = self.request.data.get("content", {})
        if not isinstance(content_raw, dict):
            raise ValidationError("content muss ein JSON-Objekt sein.")

        document = serializer.save(tenant=tenant, created_by=self.request.user)
        normalized_content = normalize_document_content(document.ba_type, content_raw)

        BADocumentVersion.objects.create(
            document=document,
            version_number=1,
            content=normalized_content,
            change_note="Initiale Version",
            created_by=self.request.user,
        )
        log_event(
            event_type="ba.created",
            entity_type="BADocument",
            entity_id=document.id,
            tenant=tenant,
            actor=self.request.user,
            payload={"title": document.title, "ba_type": document.ba_type},
        )

    @action(detail=True, methods=["post"])
    def add_version(self, request, pk=None):
        document = self.get_object()
        membership = request.membership
        if membership.role not in (RoleChoices.ADMIN, RoleChoices.AUTHOR):
            raise PermissionDenied("Keine Berechtigung zum Versionieren.")

        content = request.data.get("content")
        if not isinstance(content, dict):
            raise ValidationError("content muss ein JSON-Objekt sein.")

        normalized_content = normalize_document_content(document.ba_type, content)

        document.current_version += 1
        document.status = DocumentStatusChoices.DRAFT
        document.approved_by = None
        document.approved_at = None
        document.save(update_fields=["current_version", "status", "approved_by", "approved_at", "updated_at"])

        version = BADocumentVersion.objects.create(
            document=document,
            version_number=document.current_version,
            content=normalized_content,
            change_note=request.data.get("change_note", "Aktualisierung"),
            created_by=request.user,
        )

        log_event(
            event_type="ba.version_added",
            entity_type="BADocument",
            entity_id=document.id,
            tenant=document.tenant,
            actor=request.user,
            payload={"version": version.version_number},
        )
        return Response(BADocumentVersionSerializer(version).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        document = self.get_object()
        membership = request.membership
        if membership.role not in (RoleChoices.ADMIN, RoleChoices.AUTHOR):
            raise PermissionDenied("Keine Berechtigung zum Einreichen.")
        if document.status == DocumentStatusChoices.APPROVED:
            raise ValidationError("Freigegebene BA muss zuerst neu versioniert werden.")

        latest = document.versions.order_by("-version_number").first()
        if not latest:
            raise ValidationError("Keine Dokumentversion vorhanden.")

        normalized = normalize_document_content(document.ba_type, latest.content)
        validation = validate_required_content(document.ba_type, normalized)
        if not validation["is_valid"]:
            raise ValidationError(
                {
                    "detail": "BA ist fachlich unvollstaendig und kann nicht eingereicht werden.",
                    "missing_meta": validation["missing_meta"],
                    "missing_sections": validation["missing_sections"],
                }
            )

        if latest.content != normalized:
            latest.content = normalized
            latest.save(update_fields=["content"])

        document.status = DocumentStatusChoices.IN_REVIEW
        document.save(update_fields=["status", "updated_at"])

        approval = Approval.objects.create(
            document=document,
            action=ApprovalActionChoices.SUBMITTED,
            requested_by=request.user,
            note=request.data.get("note", "Zur Freigabe eingereicht"),
        )
        log_event(
            event_type="ba.submitted",
            entity_type="BADocument",
            entity_id=document.id,
            tenant=document.tenant,
            actor=request.user,
            payload={"status": document.status},
        )
        return Response(ApprovalSerializer(approval).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        document = self.get_object()
        membership = request.membership
        if membership.role != RoleChoices.ADMIN:
            raise PermissionDenied("Nur Admin darf freigeben.")
        if document.status != DocumentStatusChoices.IN_REVIEW:
            raise ValidationError("Dokument ist nicht in Pruefung.")

        document.status = DocumentStatusChoices.APPROVED
        document.approved_by = request.user
        document.approved_at = timezone.now()
        document.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])

        approval = Approval.objects.create(
            document=document,
            action=ApprovalActionChoices.APPROVED,
            requested_by=document.created_by,
            reviewed_by=request.user,
            note=request.data.get("note", "Freigegeben"),
        )
        log_event(
            event_type="ba.approved",
            entity_type="BADocument",
            entity_id=document.id,
            tenant=document.tenant,
            actor=request.user,
            payload={"status": document.status, "approved_at": document.approved_at.isoformat()},
        )
        return Response(ApprovalSerializer(approval).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        document = self.get_object()
        membership = request.membership
        if membership.role != RoleChoices.ADMIN:
            raise PermissionDenied("Nur Admin darf ablehnen.")

        document.status = DocumentStatusChoices.REJECTED
        document.save(update_fields=["status", "updated_at"])
        approval = Approval.objects.create(
            document=document,
            action=ApprovalActionChoices.REJECTED,
            requested_by=document.created_by,
            reviewed_by=request.user,
            note=request.data.get("note", "Abgelehnt"),
        )
        log_event(
            event_type="ba.rejected",
            entity_type="BADocument",
            entity_id=document.id,
            tenant=document.tenant,
            actor=request.user,
            payload={"status": document.status, "note": approval.note},
        )
        return Response(ApprovalSerializer(approval).data)

    @action(detail=True, methods=["get"])
    def versions(self, request, pk=None):
        document = self.get_object()
        queryset = document.versions.all()
        return Response(BADocumentVersionSerializer(queryset, many=True).data)

    @action(detail=True, methods=["get"])
    def export_pdf(self, request, pk=None):
        document = self.get_object()
        latest = document.versions.order_by("-version_number").first()
        if not latest:
            raise ValidationError("Keine Version fuer Export vorhanden.")

        normalized = normalize_document_content(document.ba_type, latest.content)
        if latest.content != normalized:
            latest.content = normalized
            latest.save(update_fields=["content"])

        brand_theme = getattr(document.tenant, "brand_theme", None)
        pdf_bytes = render_document_pdf(
            document_title=document.title,
            version_number=latest.version_number,
            ba_type=document.ba_type,
            content=normalized,
            tenant_name=document.tenant.name,
            document_status=document.status,
            created_by=document.created_by.full_name or document.created_by.email,
            approved_by=(document.approved_by.full_name or document.approved_by.email) if document.approved_by else "",
            approved_at=document.approved_at,
            brand_theme=brand_theme,
        )

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="ba_{document.id}_v{latest.version_number}.pdf"'
        log_event(
            event_type="ba.export_pdf",
            entity_type="BADocument",
            entity_id=document.id,
            tenant=document.tenant,
            actor=request.user,
            payload={"version": latest.version_number},
        )
        return response


class WizardSessionViewSet(TenantContextMixin, viewsets.ModelViewSet):
    serializer_class = WizardSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        tenant = self.get_request_tenant(self.request)
        return WizardSession.objects.filter(tenant=tenant, user=self.request.user)

    def perform_create(self, serializer):
        tenant = self.get_request_tenant(self.request)
        serializer.save(tenant=tenant, user=self.request.user)

    @action(detail=True, methods=["get"])
    def current_question(self, request, pk=None):
        session = self.get_object()
        questions = get_questions_for_type(session.ba_type)
        if session.step_index >= len(questions):
            return Response({"done": True, "question": None})
        return Response({"done": False, "question": questions[session.step_index]})

    @action(detail=True, methods=["post"])
    def answer(self, request, pk=None):
        session = self.get_object()
        if session.status != WizardStatusChoices.ACTIVE:
            raise ValidationError("Wizard ist bereits abgeschlossen.")

        questions = get_questions_for_type(session.ba_type)
        if session.step_index >= len(questions):
            session.status = WizardStatusChoices.COMPLETED
            session.save(update_fields=["status", "updated_at"])
            return Response({"done": True})

        expected = questions[session.step_index]
        answer_text = request.data.get("answer", "").strip()
        if not answer_text:
            raise ValidationError("Antwort darf nicht leer sein.")

        answers = dict(session.answers)
        answers[expected["key"]] = answer_text
        session.answers = answers
        session.step_index += 1
        if session.step_index >= len(questions):
            session.status = WizardStatusChoices.COMPLETED
        session.save(update_fields=["answers", "step_index", "status", "updated_at"])

        return Response({"done": session.status == WizardStatusChoices.COMPLETED, "step_index": session.step_index})

    @action(detail=True, methods=["post"])
    def generate_draft(self, request, pk=None):
        session = self.get_object()
        if session.status != WizardStatusChoices.COMPLETED:
            raise ValidationError("Wizard muss zuerst abgeschlossen werden.")

        tenant = self.get_request_tenant(request)
        membership = request.membership
        if membership.role not in (RoleChoices.ADMIN, RoleChoices.AUTHOR):
            raise PermissionDenied("Keine Berechtigung zum Erstellen.")

        generated_content = build_wizard_draft_content(session.ba_type, session.answers)

        document = BADocument.objects.create(
            tenant=tenant,
            title=request.data.get("title", "Neue Betriebsanweisung"),
            ba_type=session.ba_type,
            created_by=request.user,
            status=DocumentStatusChoices.DRAFT,
        )
        BADocumentVersion.objects.create(
            document=document,
            version_number=1,
            content=generated_content,
            change_note="Erzeugt aus Wizard",
            created_by=request.user,
        )
        log_event(
            event_type="wizard.generated_document",
            entity_type="BADocument",
            entity_id=document.id,
            tenant=tenant,
            actor=request.user,
            payload={"wizard_id": session.id, "ba_type": session.ba_type},
        )
        return Response(BADocumentSerializer(document).data, status=status.HTTP_201_CREATED)


class AISuggestionViewSet(TenantContextMixin, viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=["post"])
    def suggest_section(self, request):
        self.get_request_tenant(request)
        section_key = request.data.get("section_key", "")
        context = request.data.get("context", {})
        if not section_key:
            raise ValidationError("section_key ist erforderlich.")
        if not isinstance(context, dict):
            raise ValidationError("context muss ein JSON-Objekt sein.")
        suggestion = build_ai_suggestion(section_key, context)
        return Response({"section_key": section_key, "suggestion": suggestion})
