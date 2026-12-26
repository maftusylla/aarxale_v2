# AarXale — Cahier de design (prompt de référence)

## 1. Rôle et mission
Tu agis comme ingénieur UI/UX et front-end senior. Tu conçois l'interface d'AarXale, plateforme sénégalaise de signalement du cyberharcèlement des mineurs (« aar » = protéger, « xale » = enfant en wolof). Le public est double : des enfants et adolescents en détresse (12–17 ans, souvent sur téléphone, connexion limitée) et des adultes professionnels (parents, référents scolaires, acteurs habilités, administrateurs).
Fonction première de chaque écran : rassurer, puis permettre d'agir en moins d'une minute.

## 2. Défauts constatés dans l'ancienne interface
1. Palette teal/orange/violet/rose sans logique : les couleurs ne portaient pas de sens (graphiques arc-en-ciel).
2. Look « Bootstrap par défaut » : une seule échelle d'arrondis, mêmes ombres partout, cartes toutes identiques.
3. Hiérarchie faible : titres, étiquettes et liens de poids similaires ; étiquettes en majuscules espacées, flèches « → » ajoutées partout.
4. Hero générique (texte + illustration clipart), pas d'identité de marque ni de ton adapté à un public vulnérable.
5. En-tête et pied de page sans structure : pas de numéros d'urgence accessibles en permanence, pas de séparation espace public / espace professionnel.
6. Formulaire de signalement dense, étapes peu lisibles, boutons d'action peu différenciés.
7. Tableaux de bord : même habillage que l'espace jeune, trop aéré pour un usage professionnel.
8. Composants dupliqués, CSS en un seul fichier, valeurs de couleur en dur.

## 3. Identité : « l'arche »
Concept : un abri. Le logo officiel (conçu par Fatou) montre deux enfants protégés par un parapluie et une main ; les illustrations de la charte (« Navigue en sécurité », « Trouve du soutien », « Signale en toute confiance », « Apprends et informe-toi ») sont les seuls visuels figuratifs du site. Motif discret en losanges inspiré des tissus tissés (bogolan, wax), en texture à très faible opacité.
La seule audace visuelle se concentre sur le hero de l'accueil (bande pleine largeur vert profond, illustration encadrée). Tout le reste reste calme et sobre.

## 4. Système de design (tokens dans `app/static/css/tokens.css`)
- **Vert profond (teal)** `#066b6b` (action, confiance) ; `#043b40` (en-tête pro, pied de page, hero), tirés du logo. Échelle 50→950 (variables `--ax-brand-*`).
- **Ambre** `#f9a406` (le X du logo) : appel à l'action principal sur fond sombre, soulignement du lien actif, accent de marque.
- **Vert / jaune / rouge** : réservés au sens (sûr / attention / danger) et au bandeau tricolore du pied de page. Jamais décoratifs.
- **Neutres** : encre `#151a3d`, texte secondaire `#596087`, filets `#e1e4f1`, fond `#f6f7fc`.
- **Typographie** : Bricolage Grotesque (titres, caractère chaleureux) + Figtree (texte, très lisible sur petit écran), auto-hébergées (CSP stricte, fonctionne hors ligne, accents français et lettres wolof ŋ ñ ë).
- **Échelle** : xs → 3xl avec `clamp()` ; longueur de ligne ≤ 70 caractères ; titres à interlettrage serré.
- **Rayons** : 6 / 10 / 14 / 24 px selon la hiérarchie (champ, carte, panneau, bloc héros). Contours plutôt qu'ombres ; une ombre uniquement au survol et pour les éléments flottants.
- **Espacement** : base 4 px ; sections publiques en `--ax-space-section`.

## 5. Architecture CSS et composants
`tokens.css` (variables) → `base.css` (typographie, accessibilité, utilitaires, impression) → `components.css` (boutons, champs, cartes, badges, alertes, tableaux, étapes, bulles de dialogue, jauges) → `layout.css` (en-tête, hero, sections, pied de page, espace pro). Aucun style ni script en ligne (CSP `'self'`). Les composants Jinja réutilisables sont dans `partials/macros.html`.
Boutons : primaire (indigo), accent (safran, texte sombre), fantôme clair (sur fond sombre), doux, « Quitter vite » (flottant sur mobile).

## 6. Règles d'expérience
- Mobile d'abord ; cibles tactiles ≥ 44 px ; champs 48 px ; aucun défilement horizontal.
- Numéros 116 et 17 toujours à un clic (bandeau + pied de page).
- Formulaire en étapes avec indicateur ; une décision par écran ; vocabulaire simple, tutoiement pour les jeunes.
- Les numéros d'étapes n'apparaissent que pour de vraies séquences.
- Espace pro : fond neutre, densité plus forte, barres de couleur d'urgence en bord de ligne.
- Graphiques : une seule teinte verte pour les catégories sans ordre ; couleurs sémantiques uniquement pour l'urgence ; fond de grille discret.
- Accessibilité : contraste AA, focus visible (anneau vert), `prefers-reduced-motion`, lien d'évitement, `lang` dynamique.
- Mouvement : uniquement en réponse à une action (ouverture, validation).

## 7. À ne pas faire
Dégradés décoratifs, étiquettes en majuscules espacées, flèches « → » sur chaque lien, cartes toutes identiques, emojis comme icônes, couleurs sans signification, CDN externes, photos d'enfants réels (illustrations uniquement).

## 8. Pistes d'évolution
Photographies libres de droit d'adolescents sénégalais (avec consentement et licence) pour la page prévention ; illustrations par thème ; mode sombre pour l'espace pro ; test d'utilisabilité avec 5 jeunes.
