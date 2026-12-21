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
      if (!r) return "—";
      var lab = formulaire.querySelector("label[for='" + r.id + "']");
      return r.dataset.libelle || (lab ? lab.textContent.trim() : r.value);
    };

    var majRecap = function () {
      var set = function (cle, val) { var el = formulaire.querySelector("[data-recap=" + cle + "]"); if (el) el.textContent = val || "—"; };
      set("categorie", valeurRadio("categorie"));
      set("plateforme", valeurRadio("plateforme"));
      set("frequence", valeurRadio("frequence"));
      var d = formulaire.querySelector("#description");
      set("description", d && d.value.trim() ? (d.value.trim().length > 220 ? d.value.trim().slice(0, 220) + "…" : d.value.trim()) : "—");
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
      sec.querySelectorAll("textarea[required], input[required]:not([type=radio])").forEach(function (ch) {
        var v = ch.checkValidity();
        ch.classList.toggle("is-invalid", !v);
        if (!v && ok) ch.focus();
        ok = ok && v;
      });
      return ok;
    };

    btnSuiv.addEventListener("click", function () { if (etapeValide(courant)) afficher(courant + 1); });
    btnPrec.addEventListener("click", function () { afficher(courant - 1); });
    formulaire.addEventListener("submit", function (e) {
      for (var k = 1; k <= total; k++) {
        if (!etapeValide(k)) { e.preventDefault(); afficher(k); return; }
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
      var majC = function () { compteur.textContent = desc.value.length + " / 5000"; if (desc.value.length >= 10) desc.classList.remove("is-invalid"); desc.setAttribute("aria-invalid", desc.classList.contains("is-invalid")); };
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

    // Après une erreur serveur : reprendre à l'étape des détails si la situation est déjà choisie
    afficher(formulaire.querySelector("input[name=categorie]:checked") && formulaire.dataset.erreur ? 2 : 1, false);
  }

  // Inscription : champs selon le rôle
  var form = document.getElementById("form-inscription");
  if (form) {
    var majRole = function () {
      var role = (form.querySelector("input[name=role]:checked") || {}).value;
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
      var niveaux = [["10%", "#e11d48", "Trop court"], ["35%", "#f97316", "Faible"], ["60%", "#eab308", "Correct"], ["85%", "#10b981", "Bon"], ["100%", "#0d9488", "Excellent"]];
      var n = niveaux[s];
      force.style.width = v ? n[0] : "0"; force.style.background = n[1];
      forceLib.textContent = v ? "Force : " + n[2] : "8 caractères minimum, lettres et chiffres.";
    });
  }

  // ------------------------------------------------------------------
  // Fichiers : liste avec tailles et blocage au-delà de la limite serveur
  // ------------------------------------------------------------------
  var taille = function (o) {
    if (o < 1024) return o + " o";
    if (o < 1048576) return Math.round(o / 1024) + " Ko";
    return (o / 1048576).toFixed(1).replace(".", ",") + " Mo";
  };
  document.querySelectorAll("input[type=file][data-max-octets]").forEach(function (champ) {
    var max = +champ.dataset.maxOctets;
    var info = document.getElementById((champ.getAttribute("aria-describedby") || "").split(" ").pop());
    var form = champ.closest("form");
    var verifier = function () {
      var total = 0, noms = [];
      Array.prototype.forEach.call(champ.files, function (f) { total += f.size; noms.push(f.name + " (" + taille(f.size) + ")"); });
      var tropLourd = total > max;
      champ.classList.toggle("is-invalid", tropLourd);
      champ.setAttribute("aria-invalid", tropLourd);
      if (info) {
        info.classList.toggle("text-danger", tropLourd);
        info.textContent = tropLourd ? champ.dataset.msgTropLourd.replace("{taille}", taille(total))
                                      : (noms.length ? "✓ " + noms.join(", ") : "");
      }
      return !tropLourd;
    };
    champ.addEventListener("change", verifier);
    if (form) form.addEventListener("submit", function (e) {
      if (!verifier()) { e.preventDefault(); e.stopImmediatePropagation(); champ.focus(); }
    }, true);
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

  // Lignes de tableau cliquables
  document.querySelectorAll(".ligne-cliquable").forEach(function (tr) {
    tr.addEventListener("click", function (e) {
      if (e.target.closest("a, button, form")) return;
      window.location = tr.dataset.href;
    });
  });

  // Fil de discussion : défiler en bas
  document.querySelectorAll(".fil").forEach(function (f) { f.scrollTop = f.scrollHeight; });

  // Rapport imprimable
  var imprimer = document.getElementById("imprimer");
  if (imprimer) imprimer.addEventListener("click", function () { window.print(); });

  // Graphiques du tableau de bord
  if (window.Chart) {
    Chart.defaults.font.family = '"Jakarta", system-ui, sans-serif';
    Chart.defaults.color = "#536569";
    var palette = ["#0d9488", "#f97316", "#7c3aed", "#2563eb", "#e11d48", "#eab308", "#14b8a6", "#ec4899", "#64748b", "#0ea5e9"];
    document.querySelectorAll("canvas.graphique").forEach(function (c) {
      var type = c.dataset.type;
      var horizontal = c.dataset.horizontal === "1";
      var labels = JSON.parse(c.dataset.labels || "[]");
      var values = JSON.parse(c.dataset.values || "[]");
      var couleurs = c.dataset.couleurs ? JSON.parse(c.dataset.couleurs) : palette;
      var ctx = c.getContext("2d");
      var degrade = ctx.createLinearGradient(0, 0, 0, 260);
      degrade.addColorStop(0, "rgba(13,148,136,.28)");
      degrade.addColorStop(1, "rgba(13,148,136,0)");
      var grille = { color: "#eef3f2", drawBorder: false };
      new Chart(c, {
        type: type,
        data: {
          labels: labels,
          datasets: [{
            data: values,
            backgroundColor: type === "line" ? degrade : couleurs,
            borderColor: type === "line" ? "#0d9488" : (type === "doughnut" ? "#fff" : couleurs),
            borderWidth: type === "line" ? 3 : (type === "doughnut" ? 3 : 0),
            borderRadius: type === "bar" ? 8 : 0,
            maxBarThickness: 38,
            pointBackgroundColor: "#fff", pointBorderColor: "#0d9488", pointBorderWidth: 2, pointRadius: 4,
            fill: type === "line",
            tension: .35,
          }],
        },
        options: {
          indexAxis: horizontal ? "y" : "x",
          cutout: type === "doughnut" ? "68%" : undefined,
          plugins: {
            legend: { display: type === "doughnut", position: "bottom", labels: { usePointStyle: true, boxWidth: 8, padding: 14 } },
            tooltip: { backgroundColor: "#0b1f24", padding: 10, cornerRadius: 10, displayColors: false },
          },
          scales: type === "doughnut" ? {} : {
            x: { grid: horizontal ? grille : { display: false }, beginAtZero: true, ticks: { precision: 0 } },
            y: { grid: horizontal ? { display: false } : grille, beginAtZero: true, ticks: { precision: 0 } },
          },
          maintainAspectRatio: false,
        },
      });
    });
  }
})();
