"""Traductions français / wolof des écrans destinés aux mineurs et au public.

Les traductions wolof sont une première version : à faire relire par des
locuteurs et, idéalement, tester avec des élèves (chap. 6.4).

Deux mécanismes :
- t(cle) pour les textes d'interface (dictionnaire TEXTES) ;
- tl(groupe, cle, defaut) pour les libellés métier (catégories, statuts…)
  dont la version française vit dans models.py.
"""
from flask import session
from flask_login import current_user

LANGUES = {"fr": "Français", "wo": "Wolof"}

TEXTES = {
    "accueil": {"fr": "Accueil", "wo": "Kër"},
    "signaler": {"fr": "Signaler", "wo": "Yëgle"},
    "signaler_long": {"fr": "Signaler une situation", "wo": "Yëgle lu xew"},
    "suivre": {"fr": "Suivre mon signalement", "wo": "Topp sama yëgle"},
    "prevention": {"fr": "Se protéger en ligne", "wo": "Aar sa bopp ci internet"},
    "urgence": {"fr": "Danger immédiat", "wo": "Musiba bu jot"},
    "connexion": {"fr": "Se connecter", "wo": "Dugg"},
    "inscription": {"fr": "Créer un compte", "wo": "Ubbi kont"},
    "deconnexion": {"fr": "Se déconnecter", "wo": "Génn"},
    "mes_dossiers": {"fr": "Mes dossiers", "wo": "Samay dossier"},
    "quitter_vite": {"fr": "Quitter vite", "wo": "Génn gaaw"},
    "langue": {"fr": "Langue", "wo": "Làkk"},
    "plus": {"fr": "Plus", "wo": "Yeneen"},
    "hero_titre": {
        "fr": "Quelqu'un te fait du mal en ligne\u00a0? Tu n'es pas seul(e).",
        "wo": "Am na ku lay def lu bon ci internet ? Du yow rekk.",
    },
    "hero_texte": {
        "fr": "Insultes, menaces, photos partagées sans ton accord, chantage, faux comptes… "
        "Tu peux le signaler ici, même sans donner ton nom. Des personnes formées vont t'aider.",
        "wo": "Saaga, tëkkaaral, nataal yu ñu siiwal te nanguwoo, faay-faay, kont yu ñu fen… "
        "Mën nga ko yëgle fii, du sax war nga wax sa tur. Ay nit yu xam liñuy def dinañu la dimbali.",
    },
    "carte_anonyme_t": {"fr": "Anonyme si tu veux", "wo": "Mën nga nëbb sa tur"},
    "carte_anonyme": {
        "fr": "Pas besoin de nom ni de numéro : tu reçois une référence et un code secret pour suivre ton dossier.",
        "wo": "Soxlaa sa tur walla sa nimero : dinañu la jox ab référence ak ab code bu nëbbu ngir topp sa dossier.",
    },
    "carte_confidentiel_t": {"fr": "Confidentiel", "wo": "Lu nëbbu la"},
    "carte_confidentiel": {
        "fr": "Tes messages et tes captures sont chiffrés. Seules des personnes habilitées y ont accès.",
        "wo": "Say message ak say capture dañu leen làq. Nit ñi ñu ko may rekk ñoo ciy mën a dugg.",
    },
    "carte_accompagnement_t": {"fr": "Accompagnement", "wo": "Ndimbal"},
    "carte_accompagnement": {
        "fr": "Ton dossier est examiné et tu peux être orienté(e) vers une écoute, un soutien ou la police.",
        "wo": "Dinañu xool sa dossier, te mën nañu la yónnee ci ñuy déglu, ñuy dimbali walla police.",
    },
    "hero_titre_1": {"fr": "On te fait du mal en ligne\u00a0?", "wo": "Am na ku lay def lu bon ci internet ?"},
    "hero_titre_em": {"fr": "Tu n'es pas seul(e).", "wo": "Du yow rekk."},
    "conf_anonyme": {"fr": "Anonyme", "wo": "Amul tur"},
    "conf_chiffre": {"fr": "Chiffré", "wo": "Làqu"},
    "conf_gratuit": {"fr": "Gratuit", "wo": "Amul pay"},
    "conf_langues": {"fr": "Français & wolof", "wo": "Farañse ak wolof"},
    "cm_eyebrow": {"fr": "Comment ça marche", "wo": "Naka lay doxe"},
    "cm_titre": {"fr": "Trois étapes, et tu n'es plus seul(e) face à ça", "wo": "Ñetti tappe, te doo ci nekk yow rekk"},
    "cm_1_t": {"fr": "Tu racontes", "wo": "Nettali nga"},
    "cm_1": {"fr": "En 3 minutes, avec tes mots, en français ou en wolof. Tu peux ajouter des captures.",
             "wo": "Ci 3 simili, ak say baat, ci farañse walla wolof. Mën nga yokk ay capture."},
    "cm_2_t": {"fr": "Une personne formée examine", "wo": "Nit ku xam liy def xool na ko"},
    "cm_2": {"fr": "Les situations graves sont traitées en premier. Tout reste confidentiel.",
             "wo": "Li gën a metti ñoo koy jëkk. Lépp dafay nëbbu."},
    "cm_3_t": {"fr": "Tu es accompagné(e)", "wo": "Dinañu la dimbali"},
    "cm_3": {"fr": "Écoute, soutien, retrait des contenus, police si besoin : on t'oriente et on te suit.",
             "wo": "Déglu, dimbali, far li ñu siiwal, police su soxlaa : dinañu la won yoon te topp la."},
    "pro_titre": {"fr": "Parent, enseignant ou professionnel\u00a0?", "wo": "Waajur, jàngalekat walla ku liggéey ci aar xale ?"},
    "pro_texte": {"fr": "Signalez une situation, suivez les dossiers partagés et accédez aux guides de conduite à tenir.",
                  "wo": "Yëgleel lu xew, toppal dossier yi ñu la séddoo te jàng ndigal yi."},
    "urg_titre": {"fr": "En danger maintenant\u00a0?", "wo": "Ci musiba nga léegi ?"},
    "urg_texte": {"fr": "Appelle tout de suite. C'est gratuit et tu peux parler en wolof.",
                  "wo": "Woo leegi. Amul pay te mën nga wax ci wolof."},
    "lire": {"fr": "Lire", "wo": "Jàng"},
    "tout_voir": {"fr": "Tout voir", "wo": "Xool lépp"},
    "etape_1": {"fr": "Ce qui s'est passé", "wo": "Li xew"},
    "etape_2": {"fr": "Les détails", "wo": "Li ci des"},
    "etape_3": {"fr": "Preuves et envoi", "wo": "Firnde ak yónnee"},
    "suivant": {"fr": "Continuer", "wo": "Kontine"},
    "precedent": {"fr": "Retour", "wo": "Dellu"},
    "recap": {"fr": "Récapitulatif", "wo": "Li nga bind"},
    "etape_1_aide": {"fr": "Choisis ce qui ressemble le plus à ta situation. Ce n'est pas grave si ce n'est pas parfait.",
                     "wo": "Tànnal li gën a nirook li la dal. Du dara su matul."},
    "sans_compte":{"fr": "Signaler sans compte", "wo": "Yëgle te amoo kont"},
    "conseils_titre": {"fr": "Les bons réflexes", "wo": "Li war a def"},
    "conseil_1": {"fr": "Ne réponds pas et ne te venge pas.", "wo": "Bul tontu te bul feyyu."},
    "conseil_2": {"fr": "Ne supprime rien : fais des captures d'écran.", "wo": "Bul far dara : def ay capture."},
    "conseil_3": {"fr": "Bloque et signale le compte sur l'application.", "wo": "Bloquer ko te yëgle kont bi ci application bi."},
    "conseil_4": {"fr": "Parles-en à un adulte de confiance.", "wo": "Waxal ko ak mag ngay wóolu."},
    "danger_bandeau": {
        "fr": "En danger maintenant\u00a0? Appelle le 116 (gratuit) ou la police au 17.",
        "wo": "Ci musiba nga léegi ? Woo 116 (amul pay) walla police 17.",
    },
    "f_quoi": {"fr": "Que s'est-il passé\u00a0?", "wo": "Lan moo xew ?"},
    "f_ou": {"fr": "Sur quelle application\u00a0?", "wo": "Ci ban application ?"},
    "f_quand": {"fr": "Quand cela a-t-il commencé\u00a0?", "wo": "Kañ la tàmbali ?"},
    "f_freq": {"fr": "Combien de fois\u00a0?", "wo": "Ñaata yoon ?"},
    "f_qui": {"fr": "Qui fait cela\u00a0?", "wo": "Kan moo koy def ?"},
    "f_desc": {"fr": "Raconte avec tes mots", "wo": "Nettali ko ak say baat"},
    "f_desc_aide": {
        "fr": "Tu peux écrire en français ou en wolof. N'écris pas ton nom complet ni ton adresse.",
        "wo": "Mën nga bind ci farañse walla ci wolof. Bul bind sa tur bu mat walla fi nga dëkk.",
    },
    "f_messages": {"fr": "Colle ici les messages reçus (facultatif)", "wo": "Def fii message yi ñu la yónnee (bu la neexee)"},
    "f_danger": {"fr": "Je suis en danger maintenant", "wo": "Maa ngi ci musiba léegi"},
    "f_intime": {
        "fr": "Des photos ou vidéos de moi ont été partagées (ou on menace de le faire)",
        "wo": "Dañu siiwal sama nataal walla sama video (walla ñu ngi koy tëkkaaral)",
    },
    "f_age": {"fr": "Ton âge", "wo": "Sa at"},
    "f_preuve": {"fr": "Ajouter des captures d'écran (facultatif)", "wo": "Yokk ay capture (bu la neexee)"},
    "envoyer": {"fr": "Envoyer", "wo": "Yónnee"},
    "confidentiel": {
        "fr": "Ce que tu écris est chiffré et lu uniquement par des personnes habilitées.",
        "wo": "Li nga bind dañu ko làq, nit ñi ñu ko may rekk ñoo koy jàng.",
    },
}


TEXTES.update({
    "err_reference": {"fr": "La référence commence par AX-, puis l'année et 6 caractères.", "wo": "Référence bi AX- lay tàmbali, at mi, ba noppi 6 araf."},
    "err_code": {"fr": 'Le code contient 8 lettres ou chiffres.', "wo": 'Code bi 8 leetar walla chiffre la.'},
    "err_tel": {"fr": 'Numéro invalide : chiffres, espaces et + uniquement.', "wo": 'Nimero bi baaxul.'},
    "err_400": {"fr": "La demande n'a pas pu être traitée. Reviens en arrière et réessaie.", "wo": 'Mënuñu ko def. Dellul te jéemaat.'},
    "err_csrf": {"fr": 'La page a expiré. Reviens en arrière, actualise-la et réessaie.', "wo": 'Xët wi jeex na. Dellul, yeesal ko te jéemaat.'},
    "err_obligatoire": {"fr": "Ce champ est obligatoire.", "wo": "Fàww nga feesal fii."},
    "err_espaces": {"fr": "Des espaces ne suffisent pas : écris quelque chose.", "wo": "Espace doŋŋ du doy : bindal dara."},
    "err_case": {"fr": "Coche cette case pour continuer.", "wo": "Dëggalal case bii ngir wéy."},
    "err_liste": {"fr": "Choisis une réponse dans la liste.", "wo": "Tànnal ci liste bi."},
    "err_court": {"fr": 'Écris un peu plus.', "wo": 'Bindal lu gën a bari.'},
    "err_choix": {"fr": 'Choisis une des réponses proposées.', "wo": 'Tànnal benn ci tontu yi.'},
    "err_date_future": {"fr": 'La date ne peut pas être dans le futur.', "wo": 'Bis bi mënul nekk ci ëllëg.'},
    "err_date_ancienne": {"fr": 'Cette date est trop ancienne.', "wo": 'Bis bii yàgg na lool.'},
    "err_date_invalide": {"fr": 'Date incomplète ou invalide.', "wo": 'Bis bi matul walla baaxul.'},
    "err_nombre": {"fr": 'Entre un nombre valide.', "wo": 'Bindal ab nimero bu baax.'},
    "err_email": {"fr": 'Adresse e-mail invalide.', "wo": 'Adresse e-mail bi baaxul.'},
    "err_mdp": {"fr": 'Au moins 8 caractères avec des lettres et des chiffres.', "wo": '8 araf lu néew, ak ay leetar ak ay chiffre.'},
    "err_identique": {"fr": 'Les deux mots de passe ne correspondent pas.', "wo": 'Ñaari mots de passe yi niroowuñu.'},
    "err_pseudo": {"fr": '3 à 40 caractères : lettres, chiffres, . _ - (sans espace).', "wo": '3 ba 40 araf : leetar, chiffre, . _ - (amul espace).'},
    "err_fichier_vide": {"fr": 'Ce fichier est vide.', "wo": 'Fichier bii amul dara.'},
    "err_fichier_type": {"fr": 'Type de fichier non accepté (images PNG, JPG, GIF, WEBP, PDF, texte, audio, vidéo MP4).', "wo": 'Xeetu fichier bii nanguwuñu ko.'},
    "err_etab_nom": {"fr": "Écris le nom de l'établissement, ou reviens à « Choisir ».", "wo": 'Bindal turu lekool bi, walla nga dellu ci « Tànn ».'},
    "etab_autre": {"fr": "Il n'est pas dans la liste (l'écrire)", "wo": 'Nekkul ci liste bi (bind ko)'},
    "etab_nom": {"fr": "Nom de l'établissement", "wo": 'Turu lekool bi'},
    "etab_exemple": {"fr": 'Ex. : CEM de mon quartier, commune', "wo": 'Misaal : turu lekool bi, commune bi'},
    "etab_hors_liste_partage": {"fr": 'Un établissement hors liste ne peut pas consulter le dossier.', "wo": 'Lekool bu nekkul ci liste bi mënul gis dossier bi.'},
    # --- Navigation, pied de page, divers
    "aller_contenu": {"fr": "Aller au contenu", "wo": "Dem ci li ci biir"},
    "confidentialite": {"fr": "Confidentialité", "wo": "Sutura"},
    "pied_slogan": {"fr": "prévenir, signaler et accompagner face au cyberharcèlement des mineurs.",
                    "wo": "aar, yëgle te dimbali xale yi ñuy sonal ci internet."},
    "urgence_pied": {"fr": "Urgence : 116 / 17", "wo": "Musiba : 116 / 17"},
    "ecoute_enfants": {"fr": "Écoute enfants", "wo": "Déglu xale yi"},
    "police": {"fr": "Police", "wo": "Police"},
    "guides": {"fr": "Guides", "wo": "Ndigal"},
    "plus_aide": {"fr": "Plus d'aide", "wo": "Ndimbal yu gën a bari"},
    "appeler": {"fr": "Appeler", "wo": "Woo"},
    "retour": {"fr": "Retour", "wo": "Dellu"},
    "copier": {"fr": "Copier", "wo": "Duppi"},
    "copie": {"fr": "Copié !", "wo": "Duppi nañu ko !"},
    "facultatif": {"fr": "facultatif", "wo": "bu la neexee"},
    "etape_x_sur_y": {"fr": "Étape {n} sur {total} : {titre}", "wo": "Tappe {n} ci {total} : {titre}"},
    "menu": {"fr": "Menu", "wo": "Menu"},
    # --- Erreurs
    "err_titre": {"fr": "Oups…", "wo": "Waaw…"},
    "err_403": {"fr": "Tu n'as pas accès à cette page.", "wo": "Amoo sañ-sañ ci xët wii."},
    "err_404": {"fr": "Cette page n'existe pas ou a été déplacée.", "wo": "Xët wii amul walla dañu ko randal."},
    "err_413": {"fr": "Fichier trop volumineux (10 Mo maximum au total).", "wo": "Fichier bi dafa rëy lool (10 Mo rekk ci lépp)."},
    "err_500": {"fr": "Un problème est survenu de notre côté. Réessaie dans un instant.",
                "wo": "Am na jafe-jafe ci sunu wàll. Jéemaatal ci kanam."},
    # --- Espace jeune
    "salut": {"fr": "Salut", "wo": "Nanga def"},
    "dossiers_en_cours_1": {"fr": "Tu as 1 dossier en cours. On s'en occupe.", "wo": "Am nga benn dossier buñuy toppatoo."},
    "dossiers_en_cours_n": {"fr": "Tu as {n} dossiers en cours. On s'en occupe.", "wo": "Am nga {n} dossier yuñuy toppatoo."},
    "parle_ici": {"fr": "Si quelque chose te dérange en ligne, tu peux en parler ici, à tout moment.",
                  "wo": "Su dara di la jaaxal ci internet, mën nga ko wax fii, saa su la neexee."},
    "rien_signale": {"fr": "Tu n'as encore rien signalé. Si quelque chose te dérange en ligne, n'hésite pas.",
                     "wo": "Yëgleeguloo dara. Su dara di la jaaxal ci internet, bul ragal."},
    "lier_parent": {"fr": "Lier un parent", "wo": "Boole ak sa waajur"},
    "lier_parent_aide": {"fr": "Donne ce code à ton parent. Il ne verra que ce que tu choisis de partager.",
                         "wo": "Jox sa waajur code bii. Dina gis rekk li yow nga tànn."},
    "nouveau_code": {"fr": "Créer un nouveau code", "wo": "Defar beneen code"},
    "parents_lies": {"fr": "Parents liés", "wo": "Waajur yi nga boole"},
    "retirer": {"fr": "Retirer", "wo": "Far"},
    "confirmer_retrait": {"fr": "Retirer ce parent\u00a0? Il ne verra plus tes dossiers.",
                          "wo": "Far waajur bii ? Du gis sa dossier yi ba noppi."},
    "aucun_dossier": {"fr": "Aucun dossier pour l'instant.", "wo": "Amul benn dossier léegi."},
    "appli_non_precisee": {"fr": "Application non précisée", "wo": "Application bi xamul"},
    # --- Formulaire de signalement
    "qui_signale": {"fr": "Qui fait ce signalement\u00a0?", "wo": "Kan moo def yëgle bii ?"},
    "decl_victime": {"fr": "Je suis la victime", "wo": "Man la ko dal"},
    "decl_parent": {"fr": "Je suis un parent", "wo": "Waajur laa"},
    "decl_temoin": {"fr": "Je suis témoin", "wo": "Seede laa"},
    "danger_appelle": {"fr": "Appelle d'abord. Tu pourras finir ce formulaire ensuite : ton dossier sera traité en priorité.",
                       "wo": "Woo jëkk. Mën ngaa matal formulaire bi ginnaaw : sa dossier lañuy jëkk."},
    "tel_116": {"fr": "116 : écoute gratuite", "wo": "116 : déglu, amul pay"},
    "tel_17": {"fr": "17 : police", "wo": "17 : police"},
    "err_categorie": {"fr": "Choisis une situation pour continuer.", "wo": "Tànnal li la dal ngir wéy."},
    "err_description": {"fr": "Écris au moins quelques mots (10 caractères).", "wo": "Bindal ay baat (10 araf lu néew)."},
    "age_victime": {"fr": "Âge de la victime", "wo": "Atu ki ko dal"},
    "etablissement": {"fr": "Établissement scolaire", "wo": "Lekool"},
    "desc_exemple": {"fr": "Ex. : Depuis lundi, dans le groupe de la classe…", "wo": "Misaal : Li dale altine, ci groupe bu klaas bi…"},
    "messages_exemple": {"fr": "Colle ici les messages tels que tu les as reçus", "wo": "Def fii message yi ni ñu ko la yónnee"},
    "preuve_aide": {"fr": "Captures d'écran, PDF, audio ou vidéo. 10 Mo maximum au total. Les fichiers sont chiffrés dès leur arrivée.",
                    "wo": "Capture, PDF, audio walla video. 10 Mo rekk ci lépp. Dañu leen di làq bu ñu agsee."},
    "trop_lourd": {"fr": "Trop lourd : {taille} au total, 10 Mo maximum. Retire un fichier ou choisis une capture plus légère.",
                   "wo": "Dafa diis lool : {taille} ci lépp, 10 Mo rekk. Far benn fichier walla tànn capture bu gën a woyof."},
    "qui_voit": {"fr": "Qui peut voir ce dossier\u00a0?", "wo": "Kan moo mën a gis dossier bii ?"},
    "qui_voit_aide": {"fr": "En plus des personnes habilitées. Tu pourras changer d'avis plus tard.",
                      "wo": "Ci kaw nit ñi ñu ko may. Mën ngaa soppi xalaat ginnaaw."},
    "partage_lecture": {"fr": "Les personnes avec qui le dossier est partagé peuvent seulement le lire : elles ne peuvent ni écrire ni ajouter de preuve.",
                        "wo": "Ñi ñu séddoo dossier bi, jàng ko rekk lañu mën: mënuñu ci bind, mënuñu ci yokk firnde."},
    "lecture_seule": {"fr": "Ce dossier est partagé avec vous en lecture seule : vous pouvez le consulter, sans envoyer de message ni ajouter de preuve.",
                        "wo": "Séddoo nañu la dossier bii ngir nga jàng ko rekk: mën nga ko xool, waaye mënoo yónnee message, mënoo yokk firnde."},
    "voir_parents": {"fr": "Mes parents liés à mon compte", "wo": "Samay waajur yu ma boole"},
    "voir_ecole": {"fr": "Le référent de mon établissement", "wo": "Ki toppatoo ci sama lekool"},
    "recap_situation": {"fr": "Situation", "wo": "Li xew"},
    "recap_appli": {"fr": "Application", "wo": "Application"},
    "recap_frequence": {"fr": "Fréquence", "wo": "Ñaata yoon"},
    "recap_recit": {"fr": "Ton récit", "wo": "Sa nettali"},
    "envoi_en_cours": {"fr": "Envoi…", "wo": "Mu ngi koy yónnee…"},
    "prends_temps": {"fr": "Prends ton temps. Tu peux revenir en arrière à tout moment avant d'envoyer.",
                     "wo": "Bul gaaw. Mën ngaa dellu ginnaaw saa su la neexee balaa ngay yónnee."},
    "anonyme_intro": {"fr": "Pas besoin de donner ton nom. À la fin, tu recevras une référence et un code secret pour suivre ton dossier.",
                      "wo": "Soxlaa sa tur. Ci mujj gi, dinañu la jox ab référence ak ab code bu nëbbu ngir topp sa dossier."},
    "deja_compte": {"fr": "Tu as un compte\u00a0?", "wo": "Am nga kont ?"},
    # --- Aside
    "ensuite": {"fr": "Ce qui se passe ensuite", "wo": "Li ciy topp"},
    "ensuite_1_t": {"fr": "Ton dossier est reçu", "wo": "Sa dossier agsi na"},
    "ensuite_1": {"fr": "Il est chiffré et reçoit une référence.", "wo": "Dañu koy làq te jox ko ab référence."},
    "ensuite_2_t": {"fr": "Une personne formée le lit", "wo": "Nit ku xam liy def dina ko jàng"},
    "ensuite_2": {"fr": "Les situations les plus graves passent en premier.", "wo": "Li gën a metti ñoo koy jëkk."},
    "ensuite_3_t": {"fr": "On te répond ici", "wo": "Fii lañuy tontu"},
    "ensuite_3": {"fr": "Tu peux échanger, ajouter des preuves et être orienté(e).",
                  "wo": "Mën ngaa waxtaan, yokk ay firnde te ñu won la yoon."},
    # --- Confirmation
    "conf_titre": {"fr": "Bien reçu. Tu as eu raison de parler.", "wo": "Agsi na. Def nga lu baax ci wax ko."},
    "conf_texte": {"fr": "Une personne habilitée va examiner ton signalement. Tu n'as plus à porter ça seul(e).",
                   "wo": "Nit ku ñu ko may dina xool sa yëgle. Doo ko yenu yow rekk ba noppi."},
    "conf_urgent": {"fr": "Ta situation semble urgente.", "wo": "Sa mbir mel na ni dafa yàq."},
    "conf_urgent_appel": {"fr": "Si tu es en danger maintenant, appelle :", "wo": "Su fekkee ci musiba nga léegi, woo :"},
    "conf_garde": {"fr": "Garde ces deux informations", "wo": "Denc ñaari xibaar yii"},
    "conf_plus_affiche": {"fr": "elles ne seront plus affichées", "wo": "duñu leen wonaat"},
    "reference": {"fr": "Référence", "wo": "Référence"},
    "code_secret": {"fr": "Code secret", "wo": "Code bu nëbbu"},
    "conf_note": {"fr": "Fais une capture d'écran ou note-les sur un papier que toi seul(e) peux voir. Avec elles, tu pourras lire les réponses et ajouter des preuves.",
                  "wo": "Def ab capture walla bind leen ci kayit bu kenn du gis. Ak ñoom, mën ngaa jàng tontu yi te yokk ay firnde."},
    # --- Suivi
    "suivi_aide": {"fr": "Entre la référence et le code secret reçus après ton signalement.",
                   "wo": "Duggalal référence ak code bu nëbbu bi ñu la jox ginnaaw sa yëgle."},
    "ouvrir_dossier": {"fr": "Ouvrir mon dossier", "wo": "Ubbi sama dossier"},
    "fermer_dossier": {"fr": "Fermer le dossier", "wo": "Tëj dossier bi"},
    "dossier": {"fr": "Dossier", "wo": "Dossier"},
    "envoye_le": {"fr": "envoyé le", "wo": "yónnee nañu ko"},
    "declare_par": {"fr": "Déclaré par", "wo": "Ki ko yëgle"},
    "oriente_vers": {"fr": "Tu as été orienté(e) vers :", "wo": "Yónnee nañu la ci :"},
    "telephone": {"fr": "Téléphone", "wo": "Telefon"},
    "echanges": {"fr": "Échanges avec la personne qui suit ton dossier", "wo": "Waxtaan ak ki toppatoo sa dossier"},
    "acteur_habilite": {"fr": "Acteur habilité", "wo": "Ku ñu ko may"},
    "toi": {"fr": "Toi", "wo": "Yow"},
    "equipe": {"fr": "Équipe", "wo": "Ekip bi"},
    "ecrire_message": {"fr": "Écrire un message…", "wo": "Bind ab message…"},
    "envoyer_message": {"fr": "Envoyer le message", "wo": "Yónnee message bi"},
    "ce_que_tu_as_ecrit": {"fr": "Ce que tu as écrit", "wo": "Li nga bind"},
    "preuves": {"fr": "Preuves", "wo": "Firnde yi"},
    "messages_copies": {"fr": "Messages copiés", "wo": "Message yi nga duppi"},
    "aucune_preuve": {"fr": "Aucune preuve pour l'instant.", "wo": "Amul benn firnde léegi."},
    "ajouter_fichier": {"fr": "Ajouter une capture ou un fichier", "wo": "Yokk ab capture walla ab fichier"},
    "commentaire_fac": {"fr": "Commentaire (facultatif)", "wo": "Leeral (bu la neexee)"},
    "ajouter": {"fr": "Ajouter", "wo": "Yokk"},
    "coller_messages": {"fr": "Coller des messages reçus", "wo": "Def message yi ñu la yónnee"},
    "enregistrer": {"fr": "Enregistrer", "wo": "Denc"},
    "mes_parents_lies": {"fr": "Mes parents liés", "wo": "Samay waajur yu ma boole"},
    "dossier_clos": {"fr": "Ce dossier est clôturé. Si la situation recommence, fais un nouveau signalement.",
                     "wo": "Tëj nañu dossier bii. Su mbir mi delloo, defal beneen yëgle."},
    # --- Urgence
    "urg_intro": {"fr": "Si quelqu'un menace de te faire du mal, te demande de le rejoindre quelque part, ou si tu penses à te faire du mal : appelle maintenant.",
                  "wo": "Su kenn di la tëkkaaral, di la laaj nga fekki ko fenn, walla nga xalaat di gaañu sa bopp : woo léegi."},
    "en_attendant": {"fr": "En attendant", "wo": "Ba ci ñuy ñëw"},
    "urg_c1": {"fr": "Va près d'un adulte de confiance : parent, enseignant, voisin, imam, prêtre…",
               "wo": "Jege ab mag ngay wóolu : waajur, jàngalekat, dëkkandoo, imaam, àbbe…"},
    "urg_c2": {"fr": "Ne va à aucun rendez-vous proposé par la personne qui te harcèle.",
               "wo": "Bul dem ci benn ndaje bu ki lay sonal la woo."},
    "urg_c3": {"fr": "Garde ton téléphone et ne supprime pas les messages : ce sont des preuves.",
               "wo": "Denc sa telefon te bul far message yi : ay firnde lañu."},
    # --- Prévention
    "prev_intro": {"fr": "Des fiches courtes et concrètes pour reconnaître le cyberharcèlement, réagir et protéger ses comptes.",
                   "wo": "Ay kayit yu gàtt ngir xam cyberharcèlement, xam li ngay def te aar say kont."},
    "pub_tout": {"fr": "Tout", "wo": "Lépp"},
    "pub_jeunes": {"fr": "Jeunes", "wo": "Ndaw ñi"},
    "pub_parents": {"fr": "Parents", "wo": "Waajur yi"},
    "pub_ecoles": {"fr": "Établissements", "wo": "Lekool yi"},
    "pub_tous": {"fr": "Pour tous", "wo": "Ngir ñépp"},
    "aucune_ressource": {"fr": "Aucune ressource.", "wo": "Amul dara."},
    "tu_vis": {"fr": "Tu vis cette situation\u00a0?", "wo": "Lii mu ngi la dal ?"},
    "tu_vis_aide": {"fr": "Tu peux le signaler sans donner ton nom, ou appeler le 116 (gratuit).",
                    "wo": "Mën nga ko yëgle te waxuloo sa tur, walla nga woo 116 (amul pay)."},
})

# Libellés métier traduits en wolof (le français fait foi dans models.py).
LIBELLES_WO = {
    "categorie": {
        "insultes": "Saaga walla reetaan", "menaces": "Tëkkaaral", "humiliation": "Toroxtal bu dul jeex",
        "rumeurs": "Ay wax yu dul dëgg", "usurpation": "Kont bu fen / ku jël sa tur",
        "contenu_intime": "Nataal walla video yu ñu siiwal te nanguwoo",
        "chantage": "Faay-faay (xaalis, tëkkaaral ne dinañu siiwal)", "collectif": "Mbooloo mu lay sonal",
        "exclusion": "Ñu lay beddi walla lay wetal", "autre": "Leneen",
    },
    "categorie_aide": {
        "insultes": "Ñu lay saaga, reetaan la, tudd la ay tur yu bon", "menaces": "Ñu bëgg la ragalloo walla dóor la",
        "humiliation": "Ñu lay reetaan saa su nekk", "rumeurs": "Ñu ngi wax ci yow lu dul dëgg",
        "usurpation": "Am na ku def ni yow la", "contenu_intime": "Sa nataal walla sa video te nanguwoo",
        "chantage": "Ñu laaj la dara te di la tëkkaaral", "collectif": "Mbooloo mépp a ngi lay sonal",
        "exclusion": "Ñu ngi lay beddi ci lu ñu ko defe", "autre": "Leneen lu lay metti",
    },
    "frequence": {"une_fois": "Benn yoon rekk", "plusieurs": "Yoon yu bari", "continu": "Bés bu nekk lu jege"},
    "auteur": {"eleve": "Ab ndongo / ab ndaw", "adulte_connu": "Mag ma xam", "adulte_inconnu": "Mag ma xamul",
               "groupe": "Mbooloom nit", "inconnu": "Xamuma"},
    "statut": {"nouveau": "Agsi na", "en_analyse": "Ñu ngi koy xool", "en_cours": "Ñu ngi koy toppatoo",
               "oriente": "Yónnee nañu ko ci benn structure", "clos": "Tëj nañu ko"},
    "plateforme": {"SMS / appels": "SMS / woote", "Jeu en ligne": "Po ci internet", "Autre": "Leneen"},
    "declarant": {"victime": "Ki ko dal ci boppam", "parent": "Ab waajur", "ecole": "Lekool bi", "temoin": "Ab seede"},
    "age": {"moins de 10 ans": "Lu dul àgg 10 at", "10-12 ans": "10-12 at", "13-15 ans": "13-15 at", "16-17 ans": "16-17 at"},
}

# Courte aide sous chaque catégorie du formulaire (français).
AIDES_CATEGORIE_FR = {
    "insultes": "Moqueries, insultes, surnoms blessants",
    "menaces": "On veut te faire peur ou te frapper",
    "humiliation": "On se moque de toi encore et encore",
    "rumeurs": "On raconte des choses fausses sur toi",
    "usurpation": "Quelqu'un se fait passer pour toi",
    "contenu_intime": "Photos ou vidéos de toi sans ton accord",
    "chantage": "On exige quelque chose en te menaçant",
    "collectif": "Tout un groupe s'acharne sur toi",
    "exclusion": "On t'exclut ou on t'isole exprès",
    "autre": "Autre chose qui te fait du mal",
}


def langue_courante():
    langue = session.get("langue")
    if not langue and current_user and current_user.is_authenticated:
        langue = current_user.langue
    return langue if langue in LANGUES else "fr"


def t(cle, **valeurs):
    """Texte d'interface dans la langue courante ; ``valeurs`` remplit les {champs}."""
    entree = TEXTES.get(cle)
    if not entree:
        return cle
    texte = entree.get(langue_courante()) or entree["fr"]
    return texte.format(**valeurs) if valeurs else texte


def tl(groupe, cle, defaut=None):
    """Libellé métier dans la langue courante (repli : le libellé français fourni)."""
    if langue_courante() == "wo":
        traduit = LIBELLES_WO.get(groupe, {}).get(cle)
        if traduit:
            return traduit
    if groupe == "categorie_aide":
        return AIDES_CATEGORIE_FR.get(cle, "")
    return defaut if defaut is not None else cle
