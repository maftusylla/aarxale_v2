// Scripts AarXale (aucun script en ligne : compatible avec la politique CSP).
(function () {
  // Bouton « Quitter vite » : remplace l'entrée d'historique pour éviter le retour arrière
  var quitter = document.getElementById("quitter-vite");
  if (quitter) {
    quitter.addEventListener("click", function (e) {
      e.preventDefault();
      window.location.replace(quitter.href);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && e.shiftKey) window.location.replace(quitter.href);
    });
  }

  // ------------------------------------------------------------------
  // Contrôles de saisie : signalés au champ, dès qu'il est rempli ou validé
  // (le serveur refait les mêmes contrôles).
  // ------------------------------------------------------------------
  var MSG = JSON.parse(document.body.dataset.messages || "{}");
  var EXTENSIONS = /\.(png|jpe?g|gif|webp|pdf|txt|mp4|mp3|m4a|ogg)$/i;

  var taille = function (o) {
    if (o < 1024) return o + " o";
    if (o < 1048576) return Math.round(o / 1024) + " Ko";
    return (o / 1048576).toFixed(1).replace(".", ",") + " Mo";
  };

  // Espaces et caractères invisibles ne comptent pas comme du contenu
  var nettoyer = function (v) { return v.replace(/[\s\u200B-\u200D\u2060\uFEFF]+/g, " ").trim(); };

  var probleme = function (c) {
    if (c.disabled || /^(hidden|radio|submit|button|search)$/.test(c.type) || c.closest(".d-none")) return "";
    var requis = c.required || c.dataset.requis;
    if (c.type === "checkbox") return requis && !c.checked ? MSG.case : "";
    if (c.type === "file") {
      if (!c.files.length) return requis ? MSG.obligatoire : "";
      var total = 0;
      for (var i = 0; i < c.files.length; i++) {
        var f = c.files[i];
        if (!EXTENSIONS.test(f.name)) return f.name + " : " + MSG.type;
        if (!f.size) return f.name + " : " + MSG.vide;
        total += f.size;
      }
      return c.dataset.maxOctets && total > +c.dataset.maxOctets ? MSG.lourd.replace("{taille}", taille(total)) : "";
    }
    if (c.validity.badInput) return c.type === "date" ? MSG.date_invalide : MSG.nombre;
    // Un mot de passe est pris tel quel, sauf s'il n'est fait que d'espaces
    var v = c.type !== "password" ? nettoyer(c.value) : nettoyer(c.value) && c.value;
    if (c.dataset.identique) {
      if (!v) return requis ? MSG.obligatoire : "";
      return c.value !== document.getElementById(c.dataset.identique).value ? MSG.identique : "";
    }
    if (!v) {
      if (!requis) return "";
      if (c.tagName === "SELECT") return MSG.liste;
      return c.dataset.msg || (c.value ? MSG.espaces : MSG.obligatoire);
    }
    if (c.type === "date") return c.validity.rangeOverflow ? MSG.date_future : c.validity.rangeUnderflow ? MSG.date_ancienne : "";
    if (c.type === "number") return c.validity.valid ? "" : MSG.nombre;
    if (c.type === "email" && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) return MSG.email;
    if (c.dataset.pseudo && !/^[\p{L}\p{N}._-]{3,40}$/u.test(v)) return MSG.pseudo;
    if (c.dataset.mdp && !(v.length >= 8 && /\p{N}/u.test(v) && /\p{L}/u.test(v))) return MSG.mdp;
    if (c.dataset.format === "reference" && !/^AX-\d{4}-[A-Z0-9]{6}$/i.test(v)) return MSG.reference;
    if (c.dataset.format === "code8" && !/^[A-Z0-9]{8}$/i.test(v)) return MSG.code8;
    if (c.dataset.format === "tel" && !(/^\+?[0-9 ().-]+$/.test(v) && /^\D*(\d\D*){2,15}$/.test(v))) return MSG.tel;
    if (c.dataset.min && v.length < +c.dataset.min) return c.dataset.msg || MSG.court;
    return "";
  };

  var numeroMessage = 0;
  var afficherProbleme = function (c, texte) {
    var bloc = c.messageErreur;
    c.classList.toggle("is-invalid", !!texte);
    c.setAttribute("aria-invalid", !!texte);
    if (!texte) { if (bloc) bloc.classList.replace("d-block", "d-none"); return; }
    if (!bloc) {
      bloc = c.messageErreur = document.createElement("div");
      bloc.className = "invalid-feedback message-champ d-block";
      bloc.id = "msg-champ-" + ++numeroMessage;
      bloc.setAttribute("role", "alert");
      var apres = c.closest(".input-group") || c;
      // Champ et bouton sur une même ligne : le message passe sous la ligne entière
      var ligne = getComputedStyle(apres.parentNode);
      if (ligne.display === "flex" && ligne.flexDirection === "row") apres = apres.parentNode;
      if (c.type === "checkbox") c.parentNode.appendChild(bloc);
      else apres.parentNode.insertBefore(bloc, apres.nextSibling);
      // Les champs fichier gardent leur description : sa dernière entrée liste les fichiers choisis
      if (c.type !== "file") c.setAttribute("aria-describedby", ((c.getAttribute("aria-describedby") || "") + " " + bloc.id).trim());
    }
    bloc.classList.replace("d-none", "d-block");
    bloc.textContent = texte;
  };

  var controler = function (c) {
    var texte = probleme(c);
    afficherProbleme(c, texte);
    return !texte;
  };

  // Pendant un clic sur un bouton, ne rien afficher au champ quitté : le message déplacerait
  // le bouton et le clic serait perdu. L'envoi (ou « Continuer ») refait tous les contrôles.
  var clicBouton = false;
  document.addEventListener("pointerdown", function (e) { clicBouton = !!e.target.closest("button"); }, true);
  ["pointerup", "pointercancel"].forEach(function (type) {
    document.addEventListener(type, function () { setTimeout(function () { clicBouton = false; }, 0); }, true);
  });
  document.addEventListener("keydown", function () { clicBouton = false; }, true);

  document.querySelectorAll("form[method=post]").forEach(function (f) {
    f.noValidate = true;
    ["input", "change", "focusout"].forEach(function (type) {
      f.addEventListener(type, function (e) {
        var c = e.target;
        if (!c.matches("input, textarea, select")) return;
        if (clicBouton && type !== "input" && c.type !== "file") return;
        // Pendant la frappe, on ne fait que retirer une erreur corrigée
        var saisi = c.type === "file" || c.value !== "" || c.validity.badInput;
        if (c.classList.contains("is-invalid") || (type !== "input" && saisi)) controler(c);
      });
    });
    if (f.hasAttribute("data-etapes")) return;  // le parcours en étapes gère son envoi
    f.addEventListener("submit", function (e) {
      var premier = null;
      f.querySelectorAll("input, textarea, select").forEach(function (c) { if (!controler(c) && !premier) premier = c; });
      if (premier) { e.preventDefault(); e.stopImmediatePropagation(); premier.focus(); }
    });
  });

  // Saisie refusée par le serveur : remettre ce qui a été tapé et marquer les champs
  var refus = document.getElementById("saisie-refusee");
  if (refus) {
    var erreursServeur = JSON.parse(refus.dataset.erreurs || "{}");
    var valeurs = JSON.parse(refus.dataset.valeurs || "{}");
    var cible = Array.prototype.filter.call(document.querySelectorAll("form[method=post]:not([data-etapes])"), function (f) {
      return Object.keys(erreursServeur).some(function (nom) { return f.elements[nom]; });
    })[0];
    if (cible) {
      Object.keys(valeurs).forEach(function (nom) {
        Array.prototype.forEach.call(cible.querySelectorAll("input, textarea, select"), function (c) {
          if (c.name !== nom || /^(hidden|password|file)$/.test(c.type)) return;
          if (c.type === "radio" || c.type === "checkbox") c.checked = c.value === valeurs[nom];
          else c.value = valeurs[nom];
        });
      });
      var premierRefus = null;
      Object.keys(erreursServeur).forEach(function (nom) {
        var c = cible.querySelector("[name='" + nom + "']");
        if (!c || c.type === "radio") return;
        afficherProbleme(c, erreursServeur[nom]);
        premierRefus = premierRefus || c;
      });
      if (premierRefus) premierRefus.focus();
    }
  }

  // « Mon établissement n'est pas dans la liste » : affiche le champ libre
  document.querySelectorAll("[data-si-autre]").forEach(function (bloc) {
    var liste = document.getElementById(bloc.dataset.siAutre);
    var maj = function () { bloc.classList.toggle("d-none", liste.value !== "autre"); };
    liste.addEventListener("change", maj);
    maj();
  });

  // Aide « danger immédiat »
  var danger = document.getElementById("danger");
  var aide = document.getElementById("danger-aide");
  if (danger && aide) {
    var maj = function () {
      aide.classList.toggle("d-none", !danger.checked);
      var carte = danger.closest(".carte-alerte");
      if (carte) carte.classList.toggle("active", danger.checked);
    };
    danger.addEventListener("change", maj);
    maj();
  }

  // ------------------------------------------------------------------
  // Parcours de signalement en étapes
  // ------------------------------------------------------------------
  var etapes = document.querySelectorAll(".etape-form");
  if (etapes.length) {
    var formulaire = etapes[0].closest("form");
    var courant = 1, total = etapes.length;
    var btnPrec = formulaire.querySelector("[data-action=precedent]");
    var btnSuiv = formulaire.querySelector("[data-action=suivant]");
    var btnEnv = formulaire.querySelector("[data-action=envoyer]");
    var annonce = document.getElementById("annonce-etape");
    var premierAffichage = true;

    var valeurRadio = function (nom) {
      var r = formulaire.querySelector("input[name='" + nom + "']:checked");
      if (!r) return "À compléter";
      var lab = formulaire.querySelector("label[for='" + r.id + "']");
      return r.dataset.libelle || (lab ? lab.textContent.trim() : r.value);
    };

    var majRecap = function () {
      var set = function (cle, val) { var el = formulaire.querySelector("[data-recap=" + cle + "]"); if (el) el.textContent = val || "À compléter"; };
      set("categorie", valeurRadio("categorie"));
      set("plateforme", valeurRadio("plateforme"));
      set("frequence", valeurRadio("frequence"));
      var d = formulaire.querySelector("#description");
      set("description", d && d.value.trim() ? (d.value.trim().length > 220 ? d.value.trim().slice(0, 220) + "…" : d.value.trim()) : "À compléter");
    };

    var afficher = function (n, focus) {
      courant = n;
      etapes.forEach(function (e) { e.classList.toggle("actif", +e.dataset.etape === n); });
      document.querySelectorAll("[data-indicateur]").forEach(function (i) {
        var k = +i.dataset.indicateur;
        i.classList.toggle("actif", k === n);
        i.classList.toggle("fait", k < n);
      });
      btnPrec.classList.toggle("invisible", n === 1);
      btnSuiv.classList.toggle("d-none", n === total);
      btnEnv.classList.toggle("d-none", n !== total);
      if (n === total) majRecap();
      var haut = formulaire.getBoundingClientRect().top + window.scrollY - 90;
      if (window.scrollY > haut) window.scrollTo({ top: haut, behavior: "smooth" });
      // Lecteurs d'écran : annoncer l'étape et placer le focus sur son titre
      if (!premierAffichage) {
        var ind = document.querySelector("[data-indicateur='" + n + "']");
        if (annonce && ind) {
          annonce.textContent = annonce.dataset.modele.replace("{n}", n).replace("{total}", total).replace("{titre}", ind.dataset.titre || "");
        }
        var titre = formulaire.querySelector("[data-etape='" + n + "'] .etape-titre");
        if (titre && focus !== false) titre.focus({ preventScroll: true });
      }
      premierAffichage = false;
    };

    var etapeValide = function (n) {
      var sec = formulaire.querySelector("[data-etape='" + n + "']");
      var ok = true;
      if (sec.querySelector("input[name=categorie]")) {
        var choisi = !!formulaire.querySelector("input[name=categorie]:checked");
        var err = sec.querySelector("[data-erreur=categorie]");
        if (err) err.classList.toggle("d-none", choisi);
        ok = ok && choisi;
      }
      sec.querySelectorAll("input, textarea, select").forEach(function (ch) {
        var v = controler(ch);
        if (!v && ok) ch.focus();
        ok = ok && v;
      });
      return ok;
    };

    btnSuiv.addEventListener("click", function () { if (etapeValide(courant)) afficher(courant + 1); });
    btnPrec.addEventListener("click", function () { afficher(courant - 1); });
    formulaire.addEventListener("submit", function (e) {
      for (var k = 1; k <= total; k++) {
        if (!etapeValide(k)) { e.preventDefault(); afficher(k, false); etapeValide(k); return; }
      }
      btnEnv.disabled = true;
      btnEnv.setAttribute("aria-busy", "true");
      btnEnv.innerHTML = '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>';
      btnEnv.appendChild(document.createTextNode(btnEnv.dataset.libelleEnvoi || "Envoi…"));
    });
    // Choisir une catégorie fait disparaître l'erreur ; la touche Entrée ne soumet pas trop tôt
    formulaire.querySelectorAll("input[name=categorie]").forEach(function (r) {
      r.addEventListener("change", function () { var e = formulaire.querySelector("[data-erreur=categorie]"); if (e) e.classList.add("d-none"); });
    });
    formulaire.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && e.target.tagName === "INPUT" && courant < total) { e.preventDefault(); btnSuiv.click(); }
    });

    // Compteur de caractères
    var desc = formulaire.querySelector("#description");
    var compteur = formulaire.querySelector("[data-compteur=description]");
    if (desc && compteur) {
      var majC = function () { compteur.textContent = desc.value.length + " / 5000"; };
      desc.addEventListener("input", majC); majC();
    }

    // Glisser-déposer des preuves (la vérification de taille est générique, plus bas)
    var champ = document.getElementById("champ-preuves");
    var zone = document.getElementById("zone-depot");
    if (champ && zone) {
      ["dragenter", "dragover"].forEach(function (ev) { zone.addEventListener(ev, function (e) { e.preventDefault(); zone.classList.add("survol"); }); });
      ["dragleave", "drop"].forEach(function (ev) { zone.addEventListener(ev, function () { zone.classList.remove("survol"); }); });
      zone.addEventListener("drop", function (e) {
        e.preventDefault(); champ.files = e.dataTransfer.files;
        champ.dispatchEvent(new Event("change"));
      });
    }

    // Après une erreur serveur : ouvrir la première étape fautive et marquer ses champs
    var erreurs = JSON.parse(formulaire.dataset.erreurs || "{}");
    var depart = total;
    Object.keys(erreurs).forEach(function (nom) {
      var c = formulaire.querySelector("[name='" + nom + "']");
      if (!c) return;
      depart = Math.min(depart, +c.closest(".etape-form").dataset.etape);
      if (nom === "categorie") formulaire.querySelector("[data-erreur=categorie]").classList.remove("d-none");
      else if (c.type !== "radio") afficherProbleme(c, erreurs[nom]);
    });
    afficher(Object.keys(erreurs).length ? depart : 1, false);
  }

  // Inscription : champs selon le rôle
  var form = document.getElementById("form-inscription");
  if (form) {
    var majRole = function () {
      var role = (form.querySelector("input[name=role]:checked") || {}).value;
      form.querySelectorAll("[data-requis-pour]").forEach(function (el) {
        el.dataset.requis = el.dataset.requisPour === role ? "1" : "";
      });
      form.querySelectorAll("[data-pour]").forEach(function (el) {
        el.classList.toggle("d-none", el.dataset.pour.split(" ").indexOf(role) === -1);
      });
    };
    form.querySelectorAll("input[name=role]").forEach(function (r) { r.addEventListener("change", majRole); });
    majRole();
  }

  // Afficher / masquer un mot de passe
  document.querySelectorAll("[data-afficher]").forEach(function (b) {
    b.addEventListener("click", function () {
      var c = document.getElementById(b.dataset.afficher);
      c.type = c.type === "password" ? "text" : "password";
      b.innerHTML = c.type === "password" ? '<i class="bi bi-eye"></i>' : '<i class="bi bi-eye-slash"></i>';
    });
  });

  // Indicateur de force du mot de passe
  var mdp = document.getElementById("mdp1"), force = document.getElementById("force-mdp"), forceLib = document.getElementById("force-libelle");
  if (mdp && force) {
    mdp.addEventListener("input", function () {
      var v = mdp.value, s = 0;
      if (v.length >= 8) s++; if (v.length >= 12) s++;
      if (/\d/.test(v) && /[a-zA-Z]/.test(v)) s++; if (/[^a-zA-Z0-9]/.test(v)) s++;
      var niveaux = [["10%", "#c72f44", "Trop court"], ["35%", "#d9901a", "Faible"], ["60%", "#f9a406", "Correct"], ["85%", "#17794e", "Bon"], ["100%", "#17794e", "Excellent"]];
      var n = niveaux[s];
      force.style.width = v ? n[0] : "0"; force.style.background = n[1];
      forceLib.textContent = v ? "Force : " + n[2] : "8 caractères minimum, lettres et chiffres.";
    });
  }

  // Fichiers : liste des fichiers choisis avec leur taille
  document.querySelectorAll("input[type=file][data-max-octets]").forEach(function (champ) {
    var info = document.getElementById((champ.getAttribute("aria-describedby") || "").split(" ").pop());
    champ.addEventListener("change", function () {
      var noms = Array.prototype.map.call(champ.files, function (f) { return f.name + " (" + taille(f.size) + ")"; });
      if (info) info.textContent = noms.join(", ");
    });
  });

  // Confirmation avant une action irréversible (data-confirmer sur le formulaire)
  document.querySelectorAll("form[data-confirmer]").forEach(function (f) {
    f.addEventListener("submit", function (e) {
      var condition = f.dataset.confirmerSi;
      if (condition) {
        var morceaux = condition.split("="), champ = f.elements[morceaux[0]];
        if (!champ || champ.value !== morceaux[1]) return;
      }
      if (!window.confirm(f.dataset.confirmer)) e.preventDefault();
    });
  });

  // Filtres : envoi automatique au changement d'une liste ou d'une case
  document.querySelectorAll("form[data-auto-envoi]").forEach(function (f) {
    f.querySelectorAll("select, input[type=checkbox]").forEach(function (c) {
      c.addEventListener("change", function () { f.requestSubmit ? f.requestSubmit() : f.submit(); });
    });
  });

  // Largeurs dynamiques (jauges, barres) : pas de style en ligne grâce à la CSP
  document.querySelectorAll("[data-largeur]").forEach(function (el) {
    var v = Math.max(0, Math.min(100, +el.dataset.largeur || 0));
    requestAnimationFrame(function () { el.style.width = v + "%"; });
  });

  // Boutons « Copier » (référence, code secret, code de liaison)
  document.querySelectorAll("[data-copier]").forEach(function (b) {
    if (!navigator.clipboard) { b.classList.add("d-none"); return; }
    b.addEventListener("click", function () {
      var cible = document.getElementById(b.dataset.copier);
      if (!cible) return;
      navigator.clipboard.writeText(cible.textContent.trim()).then(function () {
        var avant = b.innerHTML;
        b.textContent = b.dataset.copie || "Copié !";
        setTimeout(function () { b.innerHTML = avant; }, 1800);
      });
    });
  });

  // Petits écrans : chaque ligne de tableau devient une fiche (libellés repris de l'en-tête)
  document.querySelectorAll(".table-responsive > table").forEach(function (t) {
    var tetes = t.tHead ? t.tHead.rows[0].cells : t.rows[0] && t.rows[0].cells;
    if (!tetes || t.classList.contains("table-cartes")) return;
    var libelles = Array.prototype.map.call(tetes, function (c) { return c.textContent.trim(); });
    Array.prototype.forEach.call(t.tBodies, function (corps) {
      Array.prototype.forEach.call(corps.rows, function (ligne) {
        if (ligne.querySelector("th")) return;
        Array.prototype.forEach.call(ligne.cells, function (c, i) {
          if (libelles[i] && !c.dataset.libelle && c.colSpan === 1) c.dataset.libelle = libelles[i];
        });
      });
    });
    t.classList.add("table-cartes");
  });

  // Lignes de tableau cliquables
  document.querySelectorAll(".ligne-cliquable").forEach(function (tr) {
    tr.addEventListener("click", function (e) {
      if (e.target.closest("a, button, form")) return;
      window.location = tr.dataset.href;
    });
  });

  // Rapport imprimable
  var imprimer = document.getElementById("imprimer");
  if (imprimer) imprimer.addEventListener("click", function () { window.print(); });

  // Graphiques du tableau de bord : une couleur par catégorie, valeurs toujours écrites
  if (window.Chart) {
    Chart.defaults.font.family = '"Figtree", system-ui, sans-serif';
    Chart.defaults.font.size = 13;
    Chart.defaults.color = "#4f6567";
    var trait = "#066b6b";
    // Écrit la valeur au bout de chaque barre : la lecture ne dépend pas de la couleur
    var valeurs = {
      id: "valeurs",
      afterDatasetsDraw: function (g) {
        if (g.config.type !== "bar") return;
        var x = g.ctx, couche = g.options.indexAxis === "y";
        x.save();
        x.fillStyle = "#10282b";
        x.font = '600 13px "Figtree", system-ui, sans-serif';
        x.textAlign = couche ? "left" : "center";
        x.textBaseline = couche ? "middle" : "bottom";
        g.getDatasetMeta(0).data.forEach(function (barre, i) {
          x.fillText(g.data.datasets[0].data[i], barre.x + (couche ? 6 : 0), barre.y - (couche ? 0 : 4));
        });
        x.restore();
      },
    };
    // Légende des anneaux : une entrée par catégorie, avec son nombre ; un clic masque la part
    function legendeHtml(g, noms, nombres, couleurs) {
      var liste = document.createElement("ul");
      liste.className = "legende-graphique";
      noms.forEach(function (nom, i) {
        var bouton = document.createElement("button");
        var point = document.createElement("span");
        bouton.type = "button";
        bouton.setAttribute("aria-pressed", "true");
        point.className = "point";
        point.style.backgroundColor = couleurs[i];
        bouton.appendChild(point);
        bouton.appendChild(document.createTextNode(nom + " : " + nombres[i]));
        bouton.addEventListener("click", function () {
          g.toggleDataVisibility(i);
          g.update();
          bouton.setAttribute("aria-pressed", String(g.getDataVisibility(i)));
        });
        var ligne = document.createElement("li");
        ligne.appendChild(bouton);
        liste.appendChild(ligne);
      });
      g.canvas.parentNode.insertAdjacentElement("afterend", liste);
    }
    document.querySelectorAll("canvas.graphique").forEach(function (c) {
      var type = c.dataset.type;
      var rond = type === "doughnut";
      var horizontal = c.dataset.horizontal === "1";
      var labels = JSON.parse(c.dataset.labels || "[]");
      var values = JSON.parse(c.dataset.values || "[]");
      var couleurs = c.dataset.couleurs ? JSON.parse(c.dataset.couleurs) : trait;
      var grille = { color: "#e3eded", drawBorder: false };
      var valeur = { beginAtZero: true, grace: "8%", ticks: { precision: 0 } };
      var graphique = new Chart(c, {
        type: type,
        plugins: [valeurs],
        data: {
          labels: labels,
          datasets: [{
            data: values,
            backgroundColor: type === "line" ? "rgba(6,107,107,.12)" : couleurs,
            borderColor: type === "line" ? trait : (rond ? "#fff" : couleurs),
            borderWidth: type === "bar" ? 0 : 2,
            borderRadius: type === "bar" ? 4 : 0,
            maxBarThickness: 28,
            pointBackgroundColor: "#fff", pointBorderColor: trait, pointBorderWidth: 2, pointRadius: 4,
            fill: type === "line",
            tension: 0,
          }],
        },
        options: {
          indexAxis: horizontal ? "y" : "x",
          cutout: rond ? "64%" : undefined,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },  // remplacée par une légende HTML, jamais tronquée
            tooltip: { backgroundColor: "#022a2e", padding: 10, cornerRadius: 10 },
          },
          scales: rond ? {} : {
            x: horizontal ? Object.assign({ grid: grille }, valeur) : { grid: { display: false } },
            y: horizontal ? { grid: { display: false } } : Object.assign({ grid: grille }, valeur),
          },
        },
      });
      if (rond) legendeHtml(graphique, labels, values, couleurs);
    });
  }
})();
