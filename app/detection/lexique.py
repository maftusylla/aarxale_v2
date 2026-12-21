"""Lexique pondéré français / wolof de propos potentiellement abusifs.

Chaque entrée : (expression normalisée, poids entre 0 et 1).
Le poids reflète la gravité ; les catégories « menace », « chantage » et
« incitation » sont considérées comme critiques.

IMPORTANT : ce lexique est un point de départ pour le prototype. Il doit être
relu et enrichi par des locuteurs wolophones et des acteurs de terrain
(variantes orthographiques, argot des jeunes, wolof urbain mêlé de français).
Les expressions sont écrites sous forme normalisée : minuscules, sans accents,
ë -> e, ñ -> n, lettres répétées réduites à deux.
"""

LEXIQUE = {
    "insulte": {
        "fr": [
            ("idiot", 0.4), ("idiote", 0.4), ("debile", 0.5), ("abruti", 0.5), ("abrutie", 0.5),
            ("cretin", 0.5), ("imbecile", 0.5), ("connard", 0.7), ("connasse", 0.7), ("conne", 0.6),
            ("bouffon", 0.5), ("bouffonne", 0.5), ("boloss", 0.5), ("batard", 0.7), ("salope", 0.8),
            ("pute", 0.8), ("grosse vache", 0.7), ("gros porc", 0.7), ("sale moche", 0.6),
            ("t es moche", 0.6), ("tu es moche", 0.6), ("ferme ta gueule", 0.6), ("ftg", 0.5),
            ("va te faire", 0.6), ("sale chien", 0.6), ("t es nul", 0.4), ("tu es nul", 0.4),
            ("tu es nulle", 0.4), ("t es nulle", 0.4),
        ],
        "wo": [
            ("dof", 0.4), ("doff", 0.4), ("dangay dof", 0.6), ("naaw", 0.4), ("dangay naaw", 0.6),
            ("saay saay", 0.6), ("baadoolo", 0.5), ("amul kersa", 0.5), ("amoo kersa", 0.6),
            ("sa ndey", 0.7), ("xaj bi", 0.6), ("xaj rekk", 0.6), ("mbaam", 0.5), ("mbaam xuux", 0.7),
        ],
    },
    "menace": {
        "fr": [
            ("je vais te tuer", 0.9), ("on va te tuer", 0.9), ("je vais te frapper", 0.8),
            ("on va te frapper", 0.8), ("on va te taper", 0.8), ("je vais te taper", 0.8),
            ("on va te defoncer", 0.8), ("tu vas le regretter", 0.7), ("tu vas voir", 0.5),
            ("je sais ou tu habites", 0.8), ("on sait ou tu habites", 0.8), ("a la sortie", 0.4),
            ("t es mort", 0.7), ("tu es mort", 0.7), ("fais gaffe a toi", 0.6),
        ],
        "wo": [
            ("dinaa la rey", 0.9), ("dina la rey", 0.9), ("dinanu la rey", 0.9), ("dinaa la dor", 0.8),
            ("dinanu la dor", 0.8), ("dina la dor", 0.8), ("dinga gis", 0.5), ("xam naa foo dekk", 0.8),
            ("xam nanu foo dekk", 0.8),
        ],
    },
    "chantage": {
        "fr": [
            ("sinon je publie", 0.9), ("sinon je partage", 0.9), ("sinon j envoie", 0.8),
            ("je vais publier tes photos", 0.9), ("je vais partager tes photos", 0.9),
            ("je vais tout montrer", 0.8), ("je vais envoyer a tes parents", 0.8),
            ("envoie moi des photos", 0.8), ("envoie moi une photo", 0.6), ("envoie l argent", 0.7),
            ("paye sinon", 0.9), ("photo nue", 0.9), ("photos nues", 0.9), ("video intime", 0.9),
            ("nudes", 0.8), ("nude", 0.8),
        ],
        "wo": [
            ("dinaa siiwal sa nataal", 0.9), ("dinaa siiwal", 0.8), ("dinaa yonne sa nataal", 0.9),
            ("yonnee ma nataal", 0.7), ("yonnee ma xaalis", 0.7), ("fey ma", 0.4),
            ("dinaa ko wax sa waajur", 0.7), ("su fekkee yonneewuloo ma", 0.8),
        ],
    },
    "incitation": {
        "fr": [
            ("va mourir", 0.9), ("tue toi", 1.0), ("suicide toi", 1.0), ("tu devrais disparaitre", 0.9),
            ("tu devrais mourir", 1.0), ("personne ne te regrettera", 0.9),
        ],
        "wo": [("nanga dee", 0.9), ("rey sa bopp", 1.0)],
    },
    "humiliation": {
        "fr": [
            ("personne ne t aime", 0.6), ("tout le monde se moque de toi", 0.6), ("tu sers a rien", 0.6),
            ("tu ne sers a rien", 0.6), ("la honte", 0.3), ("regardez sa tete", 0.5), ("quelle honte", 0.3),
        ],
        "wo": [
            ("kenn soppu la", 0.6), ("kenn begguloo la", 0.6), ("nepp di la ree", 0.6), ("doo dara", 0.6),
            ("amoo njarin", 0.6), ("amoo solo", 0.5),
        ],
    },
    "exclusion": {
        "fr": [
            ("virez la du groupe", 0.5), ("virez le du groupe", 0.5), ("ne l ajoutez pas", 0.4),
            ("personne ne lui parle", 0.5), ("faites tourner", 0.4), ("partagez partout", 0.5),
        ],
        "wo": [("genne ko ci groupe bi", 0.5), ("buleen ko waxal", 0.5), ("siiwal leen ko", 0.5)],
    },
}

CATEGORIES_CRITIQUES = {"menace", "chantage", "incitation"}
