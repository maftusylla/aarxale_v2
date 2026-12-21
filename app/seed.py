"""Données de démonstration (référentiels, comptes, ressources, dossiers)."""
from datetime import date, timedelta

from .extensions import db
from .models import Etablissement, LienParental, Ressource, Structure, User
from .security import random_code

MOT_DE_PASSE_DEMO = "Demo2026!"

STRUCTURES = [
    dict(nom="Allô 116 – ligne d'écoute pour enfants (Centre Ginddi)", type="ecoute", telephone="116",
         region="National", urgence=True,
         description="Numéro gratuit d'écoute, d'assistance et d'orientation pour les enfants et les parents."),
    dict(nom="Police secours", type="police", telephone="17", region="National", urgence=True,
         description="En cas de danger immédiat (menace physique, rendez-vous imposé, enlèvement)."),
    dict(nom="Division spéciale de cybersécurité (Police nationale)", type="police", telephone="",
         region="Dakar", description="Enquêtes sur les infractions commises au moyen des TIC (loi n° 2008-11). "
         "Coordonnées à compléter par l'administrateur."),
    dict(nom="Parquet – section des mineurs", type="justice", telephone="", region="Dakar",
         description="Saisine de la justice pour les faits relevant du Code pénal. Coordonnées à compléter."),
    dict(nom="Commission de protection des Données Personnelles (CDP)", type="numerique", telephone="",
         region="National", description="Plaintes relatives à la diffusion de données personnelles et d'images "
         "(loi n° 2008-12). Coordonnées à compléter."),
    dict(nom="Cellule d'Appui à la Protection de l'Enfance (CAPE)", type="social", telephone="", region="National",
         description="Coordination nationale de la protection de l'enfance, y compris en ligne."),
    dict(nom="Comité départemental de protection de l'enfant (CDPE) – Pikine", type="social", telephone="",
         region="Dakar", description="Prise en charge et suivi de proximité. Coordonnées à compléter."),
    dict(nom="Service d'écoute psychologique (structure de démonstration)", type="sante", telephone="",
         region="Dakar", description="Soutien psychologique de la victime et de sa famille."),
]

ETABLISSEMENTS = [
    dict(nom="CEM de démonstration – Pikine", type="CEM", commune="Pikine", region="Dakar"),
    dict(nom="Lycée de démonstration – Guédiawaye", type="Lycée", commune="Guédiawaye", region="Dakar"),
    dict(nom="Collège privé de démonstration – Ziguinchor", type="Collège", commune="Ziguinchor", region="Ziguinchor"),
]

RESSOURCES = [
    dict(titre="C'est quoi le cyberharcèlement ?", slug="cest-quoi-le-cyberharcelement", public="mineur", ordre=1,
         resume="Reconnaître ce qui n'est pas normal en ligne.",
         contenu="Le cyberharcèlement, c'est quand une ou plusieurs personnes utilisent internet ou le téléphone "
         "pour te blesser, te faire peur ou t'humilier, souvent de façon répétée.\n\n"
         "Cela peut prendre plusieurs formes :\n"
         "- des insultes ou des moqueries dans un groupe WhatsApp ;\n"
         "- des menaces en message privé ;\n"
         "- des rumeurs ou des montages qui circulent ;\n"
         "- un faux compte créé à ton nom ;\n"
         "- des photos ou vidéos de toi partagées sans ton accord ;\n"
         "- du chantage : « envoie-moi ça, sinon je publie ».\n\n"
         "Ce n'est jamais de ta faute. Ces actes peuvent être punis par la loi au Sénégal."),
    dict(titre="On partage mes photos ou on me fait du chantage", slug="photos-partagees-chantage", public="mineur",
         ordre=2, resume="Les étapes à suivre tout de suite.",
         contenu="Si quelqu'un menace de publier une photo ou une vidéo de toi, ou l'a déjà fait :\n\n"
         "- n'envoie rien de plus et ne paie pas : le chantage continue presque toujours ;\n"
         "- ne supprime pas la conversation : fais des captures d'écran (avec le nom du compte et la date) ;\n"
         "- signale le compte sur l'application et bloque-le ;\n"
         "- parles-en à un adulte de confiance et fais un signalement ici ;\n"
         "- appelle le 116 (gratuit) pour être écouté(e) et conseillé(e).\n\n"
         "Les personnes qui traitent ton signalement savent comment faire retirer ces contenus."),
    dict(titre="Garder des preuves", slug="garder-des-preuves", public="tous", ordre=3,
         resume="Captures d'écran, liens, dates : ce qui aide vraiment.",
         contenu="Une bonne preuve permet aux adultes et à la justice d'agir.\n\n"
         "- Fais une capture d'écran de chaque message, avec le nom ou le numéro de l'auteur visible ;\n"
         "- note la date et l'heure ;\n"
         "- copie le lien du profil ou de la publication ;\n"
         "- ne modifie pas les images (pas de recadrage, pas de filtre) ;\n"
         "- dépose-les dans ton dossier : elles sont chiffrées et leur empreinte numérique prouve qu'elles n'ont pas été modifiées."),
    dict(titre="Régler la confidentialité de tes comptes", slug="parametres-confidentialite", public="mineur", ordre=4,
         resume="WhatsApp, TikTok, Instagram : les réglages essentiels.",
         contenu="- WhatsApp : Paramètres > Confidentialité > Groupes : choisis « Mes contacts » pour éviter d'être ajouté(e) par des inconnus.\n"
         "- WhatsApp : limite qui voit ta photo de profil et ton statut.\n"
         "- TikTok et Instagram : passe ton compte en privé et désactive les messages des inconnus.\n"
         "- Partout : ne partage jamais ton mot de passe, même avec un(e) ami(e)."),
    dict(titre="Parents : repérer les signes et réagir", slug="parents-reperer-reagir", public="parent", ordre=5,
         resume="Changements de comportement, dialogue, démarches.",
         contenu="Certains signes peuvent alerter : l'enfant cache son téléphone ou au contraire ne le lâche plus, "
         "il est anxieux après avoir reçu des messages, refuse d'aller à l'école, ses résultats baissent.\n\n"
         "- Écoutez sans juger et sans confisquer le téléphone : l'enfant risquerait de ne plus rien dire ;\n"
         "- aidez-le à conserver les preuves ;\n"
         "- faites un signalement et contactez l'établissement si d'autres élèves sont impliqués ;\n"
         "- en cas de chantage ou de menace, contactez la police."),
    dict(titre="Établissements : conduite à tenir", slug="etablissements-conduite", public="ecole", ordre=6,
         resume="Protocole simple pour les chefs d'établissement et surveillants.",
         contenu="- Mettre la victime en sécurité et l'écouter dans un lieu discret ;\n"
         "- informer les parents (sauf si cela met l'enfant en danger) ;\n"
         "- conserver les preuves et enregistrer un signalement sur la plateforme ;\n"
         "- rencontrer séparément les élèves auteurs et leurs parents ;\n"
         "- organiser une action de sensibilisation dans la classe concernée."),
    dict(titre="Lan mooy cyberharcèlement ?", slug="lan-mooy-cyberharcelement", public="mineur", langue="wo", ordre=7,
         resume="Xam li nekkul lu baax ci internet.",
         contenu="Cyberharcèlement mooy bu benn nit walla ay nit jëfandikoo internet walla telefon ngir metital la, "
         "tiital la walla rusloo la, te ñuy def ko ay yoon.\n\n"
         "- saaga walla ñaawal la ci groupe WhatsApp ;\n"
         "- tëkkaaral la ci message ;\n"
         "- siiwal say nataal te nanguwoo ;\n"
         "- faay-faay : « yonnee ma lii, lu ko moy dinaa siiwal ».\n\n"
         "Du sa tooñ. Yëgle ko, ñu dimbali la."),
]


def seed(avec_dossiers=True):
    if Structure.query.first():
        return False
    for s in STRUCTURES:
        db.session.add(Structure(**s))
    etabs = [Etablissement(**e) for e in ETABLISSEMENTS]
    db.session.add_all(etabs)
    for r in RESSOURCES:
        db.session.add(Ressource(**r))
    db.session.flush()

    cape = Structure.query.filter_by(type="social").first()

    def u(pseudo, role, **kw):
        user = User(pseudonyme=pseudo, role=role, **kw)
        user.set_password(MOT_DE_PASSE_DEMO)
        db.session.add(user)
        return user

    admin = u("admin", "admin", nom_affiche="Administrateur", email="admin@aarxale.sn")
    acteur = u("acteur.cape", "acteur", nom_affiche="Fatou Ndiaye (CAPE)", email="acteur@aarxale.sn", structure_id=cape.id)
    ecole = u("ecole.pikine", "ecole", nom_affiche="Surveillant général – CEM Pikine", email="ecole@aarxale.sn", etablissement_id=etabs[0].id)
    parent = u("parent.demo", "parent", nom_affiche="Parent de démonstration", email="parent@aarxale.sn")
    awa = u("etoile221", "mineur", tranche_age="13-15 ans", etablissement_id=etabs[0].id, code_liaison=random_code(8))
    modou = u("lion_de_teranga", "mineur", tranche_age="16-17 ans", etablissement_id=etabs[1].id, langue="wo", code_liaison=random_code(8))
    db.session.flush()
    db.session.add(LienParental(parent_id=parent.id, mineur_id=awa.id))
    db.session.commit()

    if avec_dossiers:
        _dossiers_demo(awa, modou, parent, ecole, acteur, etabs)
    return True


def _dossiers_demo(awa, modou, parent, ecole, acteur, etabs):
    from .services import changer_statut, creer_signalement

    base = dict(plateforme="WhatsApp", frequence="plusieurs", auteur_type="eleve", danger_immediat=False,
                contenu_intime=False, victime_tranche_age=None, partage_parents=False, partage_ecole=False,
                etablissement_id=None, messages_colles="", date_faits=date.today() - timedelta(days=5))

    s1, _ = creer_signalement(dict(base, categorie="chantage", plateforme="Snapchat", auteur_type="adulte_inconnu",
        contenu_intime=True, partage_parents=True,
        description="Un compte que je ne connais pas a une photo de moi et me demande d'en envoyer d'autres, "
        "sinon il dit qu'il va la montrer à toute ma classe.",
        messages_colles="Envoie moi des photos sinon je publie celle que j'ai. Je sais où tu habites."),
        declarant=awa, victime=awa)

    s2, _ = creer_signalement(dict(base, categorie="insultes", partage_ecole=True, etablissement_id=etabs[0].id,
        description="Dans le groupe de la classe ils m'insultent tous les jours et se moquent de mon physique.",
        messages_colles="Grosse vache tu prends toute la place. Personne ne t'aime ici mdr"),
        declarant=awa, victime=awa)
    changer_statut(s2, "en_cours", acteur, "Nous avons pris contact avec ton établissement.")

    creer_signalement(dict(base, categorie="menaces", frequence="continu",
        description="Ñu ngi ma tëkkaaral ci WhatsApp ba noppiwuñu, dañu wax ne dinañu ma dor bu ma génnee lekool.",
        messages_colles="Dinanu la dor bu ngay génn lekool. Xam naa foo dekk, dinga gis."),
        declarant=modou, victime=modou)

    creer_signalement(dict(base, categorie="usurpation", plateforme="TikTok", frequence="une_fois",
        victime_tranche_age="13-15 ans", etablissement_id=etabs[0].id, partage_ecole=True,
        description="Un faux compte TikTok utilise le nom et les photos d'une élève de 4e pour publier des vidéos moqueuses."),
        declarant=ecole, declarant_type="ecole")

    creer_signalement(dict(base, categorie="rumeurs", plateforme="Facebook", frequence="une_fois",
        victime_tranche_age="16-17 ans",
        description="Une rumeur circule sur ma fille sur une page Facebook du quartier, je veux la faire retirer."),
        declarant=parent, declarant_type="parent")

    _historique_demo(acteur, etabs)


# Dossiers anonymes supplémentaires, répartis sur 8 semaines, pour des statistiques réalistes
HISTORIQUE = [
    ("insultes", "WhatsApp", "plusieurs", "eleve", "Ils m'appellent « grosse vache » dans le groupe de la classe.", "Grosse vache tu prends toute la place"),
    ("humiliation", "TikTok", "continu", "groupe", "Une vidéo de moi qui tombe en sport tourne avec des moqueries.", "Regardez sa tête mdrr quelle honte"),
    ("menaces", "WhatsApp", "plusieurs", "eleve", "Un garçon de ma classe dit qu'il va me frapper à la sortie.", "Je vais te frapper demain à la sortie"),
    ("exclusion", "WhatsApp", "une_fois", "groupe", "On m'a retiré du groupe de la classe et personne ne me parle.", "Virez la du groupe elle pue"),
    ("rumeurs", "Snapchat", "plusieurs", "eleve", "Ils racontent que je vole dans les sacs, c'est faux.", "Partagez partout que c'est une voleuse"),
    ("insultes", "Instagram", "plusieurs", "inconnu", "Des commentaires méchants sous toutes mes photos.", "T'es moche et bête en même temps bravo"),
    ("chantage", "Instagram", "plusieurs", "adulte_inconnu", "Un homme m'a demandé des photos et menace de tout envoyer à mes parents.", "Je vais envoyer à tes parents ce que tu m'as écrit"),
    ("usurpation", "Facebook", "une_fois", "inconnu", "Quelqu'un a créé un faux compte avec mon nom et mes photos.", ""),
    ("collectif", "WhatsApp", "continu", "groupe", "Tout un groupe se moque de moi chaque soir en audio.", "Personne ne t'aime, même ta famille"),
    ("insultes", "WhatsApp", "plusieurs", "eleve", "Dañuy saaga sama yaay ci groupe bi.", "Sa ndey, xaj bi rekk nga"),
    ("menaces", "SMS / appels", "continu", "adulte_connu", "Un voisin m'envoie des messages de menace la nuit.", "Xam naa foo dekk, dinga gis"),
    ("humiliation", "TikTok", "plusieurs", "eleve", "Ils ont fait un montage de ma photo avec un singe.", "Avec ta tête de singe tu crois que quelqu'un va t'aimer"),
    ("contenu_intime", "Snapchat", "une_fois", "eleve", "Mon ex a partagé une photo que je lui avais envoyée.", "Tes nudes vont finir sur le groupe de la classe"),
    ("rumeurs", "Facebook", "une_fois", "inconnu", "Une page du quartier publie des mensonges sur moi.", ""),
    ("insultes", "Jeu en ligne", "plusieurs", "inconnu", "Des joueurs m'insultent pendant les parties.", "Ferme ta gueule le bouffon"),
    ("exclusion", "WhatsApp", "plusieurs", "groupe", "Genne nañu ma ci groupe bi te kenn waxu ma.", "Génne ko ci groupe bi, buleen ko waxal"),
    ("chantage", "WhatsApp", "plusieurs", "adulte_inconnu", "On me demande de l'argent sinon une vidéo sera publiée.", "Paye 10000 sinon je partage la vidéo"),
    ("autre", "Telegram", "une_fois", "inconnu", "On m'ajoute sans arrêt dans des groupes bizarres.", ""),
]


def _historique_demo(acteur, etabs):
    import random

    from .models import Signalement, utcnow
    from .services import changer_statut, creer_signalement, orienter

    rnd = random.Random(2026)
    structures = Structure.query.filter(Structure.type.in_(["ecoute", "police", "social", "numerique"])).all()
    for i, (cat, plateforme, freq, auteur, desc, messages) in enumerate(HISTORIQUE):
        d = dict(categorie=cat, plateforme=plateforme, frequence=freq, auteur_type=auteur, description=desc,
                 messages_colles=messages, danger_immediat=False, contenu_intime=cat == "contenu_intime",
                 victime_tranche_age=rnd.choice(["10-12 ans", "13-15 ans", "13-15 ans", "16-17 ans"]),
                 partage_parents=False, partage_ecole=False, etablissement_id=rnd.choice(etabs).id,
                 date_faits=None)
        s, _ = creer_signalement(d, declarant=None, declarant_type=rnd.choice(["victime", "victime", "temoin", "parent"]))
        age_jours = 54 - i * 3 + rnd.randint(-1, 1)
        # Les plus anciens sont traités, les plus récents encore en attente
        if age_jours > 20:
            s.acteur_id = acteur.id
            orienter(s, rnd.choice(structures), acteur)
            changer_statut(s, "clos", acteur, "Situation prise en charge, dossier clôturé.")
        elif age_jours > 8:
            s.acteur_id = acteur.id
            changer_statut(s, rnd.choice(["en_analyse", "en_cours", "oriente"]), acteur)
        s.cree_le = utcnow() - timedelta(days=age_jours, hours=rnd.randint(0, 20))
        if s.statut == "clos":
            s.clos_le = s.cree_le + timedelta(days=rnd.randint(2, 9))
        db.session.commit()
    return Signalement.query.count()
