DEFAULT_MASTER_LAYOUT = {
    "pages": [
        {
            "number": 1,
            "blocks": [
                {"id": "hero", "label": "Hero", "x": 16, "y": 14, "w": 178, "h": 42},
                {"id": "objectives", "label": "Objectifs et competences", "x": 16, "y": 62, "w": 178, "h": 82},
                {"id": "formation", "label": "Formation", "x": 16, "y": 150, "w": 86, "h": 58},
                {"id": "prerequisites", "label": "Pre-requis", "x": 108, "y": 150, "w": 86, "h": 28},
                {"id": "recruitment", "label": "Recrutement", "x": 108, "y": 214, "w": 86, "h": 28},
                {"id": "opportunities", "label": "Debouches", "x": 16, "y": 214, "w": 86, "h": 48},
            ],
        },
        {
            "number": 2,
            "blocks": [
                {"id": "accessibility", "label": "Accessibilite", "x": 16, "y": 16, "w": 178, "h": 32},
                {"id": "evaluation", "label": "Modalites d'evaluation", "x": 16, "y": 54, "w": 178, "h": 214},
            ],
        },
    ],
}

DEFAULT_STYLE_TOKENS = {
    "accent": "#E84B2C",
    "ink": "#132238",
    "canvas": "#FFF9F4",
    "surface": "#FFFFFF",
    "muted": "#6B7280",
    "headline_font": "system-ui",
    "body_font": "system-ui",
}

STATIC_EQUIVALENCES_TEXT = (
    "Nous contacter pour etudier les eventuelles possibilites d'equivalences ou de passerelles."
)

STATIC_ACCESSIBILITY_TEXT = (
    "Pour tout besoin specifique et toute adaptation, consultez notre referente H+ :\n"
    "Virginie PREVOST : referent-handicap@ifa.asso.fr"
)

LEGAL_FOOTER_TEMPLATE = (
    "Document non contractuel etabli par le service communication du CFA Sport & Animation Rhone Alpes\n"
    "CFA Sport & Animation, 66 av. Jean Mermoz 69008 LYON · www.ifa.asso.fr · 04 37 02 17 74 "
    "Derniere date de mise a jour : {date}"
)
