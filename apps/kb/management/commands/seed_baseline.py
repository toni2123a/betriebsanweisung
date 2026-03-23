from django.core.management.base import BaseCommand

from apps.kb.models import BATypeChoices, KnowledgeTemplate, TemplateModule, TemplateStatusChoices
from apps.symbols.models import Symbol, SymbolCategoryChoices, SymbolSet


class Command(BaseCommand):
    help = "Erzeugt globale Basistemplates und Symbolsets fuer den BA-Baukasten."

    def handle(self, *args, **options):
        self._seed_templates()
        self._seed_symbols()
        self.stdout.write(self.style.SUCCESS("Baseline erfolgreich gepflegt."))

    def _seed_templates(self):
        templates = {
            BATypeChoices.HAZARDOUS_SUBSTANCE: {
                "code": "ba-gefahrstoff-standard",
                "title": "Betriebsanweisung Gefahrstoff (Standard)",
                "modules": [
                    ("taetigkeit", "Taetigkeit", True),
                    ("gefahren", "Gefahren fuer Mensch und Umwelt", True),
                    ("schutzmassnahmen", "Schutzmassnahmen und Verhaltensregeln", True),
                    ("notfall", "Verhalten im Gefahrenfall", True),
                    ("erste_hilfe", "Erste Hilfe", True),
                    ("entsorgung", "Sachgerechte Entsorgung", True),
                ],
            },
            BATypeChoices.BIOLOGICAL_AGENT: {
                "code": "ba-biostoff-standard",
                "title": "Betriebsanweisung Biostoff (Standard)",
                "modules": [
                    ("taetigkeit", "Taetigkeit", True),
                    ("biostoff", "Biostoff und Risikogruppe", True),
                    ("hygiene", "Hygiene- und Schutzmassnahmen", True),
                    ("notfall", "Verhalten bei Zwischenfaellen", True),
                    ("erste_hilfe", "Erste Hilfe", True),
                    ("entsorgung", "Entsorgung kontaminierter Materialien", True),
                ],
            },
            BATypeChoices.WORK_EQUIPMENT: {
                "code": "ba-arbeitsmittel-standard",
                "title": "Betriebsanweisung Arbeitsmittel (Standard)",
                "modules": [
                    ("arbeitsmittel", "Arbeitsmittel / Maschine", True),
                    ("gefahren", "Gefaehrdungen", True),
                    ("bedienung", "Sichere Bedienung", True),
                    ("stoerungen", "Verhalten bei Stoerung", True),
                    ("wartung", "Wartung und Instandhaltung", True),
                    ("notfall", "Notfallmassnahmen", True),
                ],
            },
        }

        for ba_type, cfg in templates.items():
            template, created = KnowledgeTemplate.objects.get_or_create(
                tenant=None,
                code=cfg["code"],
                revision=1,
                defaults={
                    "title": cfg["title"],
                    "ba_type": ba_type,
                    "status": TemplateStatusChoices.PUBLISHED,
                    "is_global": True,
                    "description": "Globale Basistemplate fuer V1.",
                },
            )
            if created:
                for index, (key, title, required) in enumerate(cfg["modules"], start=1):
                    TemplateModule.objects.create(
                        template=template,
                        key=key,
                        title=title,
                        is_required=required,
                        sort_order=index * 10,
                        guidance="Bitte anhand Gefaehrdungsbeurteilung ausfuellen.",
                    )

    def _seed_symbols(self):
        ghs_set, _ = SymbolSet.objects.get_or_create(
            tenant=None,
            name="GHS/CLP Basisset",
            defaults={
                "authority": "EU CLP / BAuA",
                "license_type": "Regulatorisches Kennzeichen",
                "allowed_use": "Fuer sicherheitsbezogene Kennzeichnung gemaess geltender Vorschriften.",
                "proof_url": "https://www.baua.de/DE/Themen/Chemikalien-Biostoffe/Gefahrstoffe/Einstufung-und-Kennzeichnung/Kennzeichnungselemente",
                "is_active": True,
            },
        )

        ghs_items = [
            ("GHS01", "Explodierende Bombe"),
            ("GHS02", "Flamme"),
            ("GHS03", "Flamme ueber Kreis"),
            ("GHS04", "Gasflasche"),
            ("GHS05", "Aetzung"),
            ("GHS06", "Totenkopf"),
            ("GHS07", "Ausrufezeichen"),
            ("GHS08", "Gesundheitsgefahr"),
            ("GHS09", "Umwelt"),
        ]

        for code, label in ghs_items:
            Symbol.objects.get_or_create(
                symbol_set=ghs_set,
                code=code,
                defaults={
                    "label": label,
                    "category": SymbolCategoryChoices.GHS,
                    "asset_url": "https://www.baua.de/DE/Themen/Chemikalien-Biostoffe/Gefahrstoffe/Einstufung-und-Kennzeichnung/Kennzeichnungselemente",
                    "legal_note": "Vor produktivem Einsatz visuelle Quelldatei und Rechte dokumentieren.",
                    "is_active": True,
                },
            )

        bio_set, _ = SymbolSet.objects.get_or_create(
            tenant=None,
            name="Biohazard Basisset",
            defaults={
                "authority": "BioStoffV",
                "license_type": "Regulatorisches Kennzeichen",
                "allowed_use": "Kennzeichnung biologischer Gefaehrdung gemaess interner BA.",
                "proof_url": "https://www.gesetze-im-internet.de/biostoffv_2013/",
                "is_active": True,
            },
        )

        Symbol.objects.get_or_create(
            symbol_set=bio_set,
            code="BIOHAZARD",
            defaults={
                "label": "Biogefaehrdung",
                "category": SymbolCategoryChoices.BIO,
                "asset_url": "https://www.gesetze-im-internet.de/biostoffv_2013/",
                "legal_note": "Vor produktivem Einsatz visuelle Quelldatei und Rechte dokumentieren.",
                "is_active": True,
            },
        )
