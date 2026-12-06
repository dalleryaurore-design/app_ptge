# Abaque provisoire volume - rendement par CropWat (en attendant les abaques OPTIRRIG de l'INRAE)
# ==============================================================================================
# Usage : Rscript outils/cropwat_abaque.R <ident> <source_climat: openmeteo|sim2> [nb_coeurs]
#
# Reproduit le plan que l'INRAE doit livrer (culture x petite region agricole x strategie x sol x annee),
# une ligne par saison simulee ; outils/abaque_construire.py en tire l'abaque par PRA et type d'annee.
#
# Entrees (donnees/) :
#   cropwat/<ident>_mailles.csv     mailles SAFRAN, PRA (pra_preparer.py)
#   climat/<ident>_<source>.csv     pluie et ET0 journalieres (climat.py)
#   climat/<ident>_drias_deltas.csv rapports mensuels DRIAS H2/H1 et H3/H1 (pra_preparer.py)
#   cropwat/cultures_ptge.csv       parametres FAO des cultures (dates de semis A VALIDER)
#
# Plan simule (choix provisoires du SGPE, a remplacer par les regles de l'INRAE) :
#   sols        superficiel (RU 50 mm, 0,40 m), moyen (RU 100 mm, 0,75 m), profond (RU 175 mm, 1,50 m)
#   strategies  pluvial    : aucune irrigation (Y0)
#               resilience : irrigation deficitaire, declenchee a mi-chemin entre la RFU et la RU
#                            (seuil = 0,5 RFU + 0,5 RU), dose jusqu'a la capacite au champ
#               optimisee  : declenchee quand l'epuisement atteint la RFU (debut du stress), dose pleine
#               confort    : declenchee a la moitie de la RFU, dose pleine (aucun stress, eau "de luxe")
#   calendriers C0 aucune restriction ; C2 interdiction du 5 au 18 aout ; C3 arret de l'irrigation au 1er aout
#               (fiche de cadrage OPTIRRIG ; dates a caler sur les arretes secheresse VigiEau)
#   climats     ref (serie observee) ; H2, H3 : serie observee x rapports mensuels DRIAS (methode des deltas),
#               strategies pluvial et optimisee, calendrier C0 seulement
#   campagne    du 1er mars au 15 octobre, sol a la capacite au champ le 1er mars
# Sortie : cropwat/<ident>_<source>_abaque_saisons.csv
.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
suppressMessages({ library(CropWat); library(parallel) })

a <- commandArgs(trailingOnly = TRUE)
ident <- a[1]; source_cl <- a[2]; n_coeurs <- if (length(a) >= 3) as.integer(a[3]) else max(1, detectCores() - 2)
ici <- dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)), winslash = "/"))
don <- file.path(dirname(ici), "donnees")

mailles <- read.csv2(file.path(don, "cropwat", paste0(ident, "_mailles.csv")), dec = ".", colClasses = c(pra = "character"))
cl <- read.csv2(file.path(don, "climat", paste0(ident, "_", source_cl, ".csv")), dec = ".")
cl$date <- as.Date(cl$date)
cl$P_mm[is.na(cl$P_mm)] <- 0; cl$ET0_mm[is.na(cl$ET0_mm)] <- 0
dl <- read.csv2(file.path(don, "climat", paste0(ident, "_drias_deltas.csv")), dec = ".")
cult <- read.csv2(file.path(don, "cropwat", "cultures_ptge.csv"), check.names = FALSE, stringsAsFactors = FALSE)
cult$sowing_date <- gsub("_", "-", cult$sowing_date)
codes <- c(MIS = "PTGE-MAIZE", SOJ = "PTGE-SOYBEAN", SOG = "PTGE-SORGHUM", TRN = "PTGE-SUNFLOWER")
SOLS <- data.frame(sol = c("superficiel", "moyen", "profond"), ru = c(50, 100, 175), prof = c(0.40, 0.75, 1.50))

# Mailles au climat identique (ERA5 a 0,25 deg : plusieurs mailles SAFRAN par point) : simulees une fois
empreinte <- tapply(seq_len(nrow(cl)), cl$id_maille, function(i) paste(round(sum(cl$P_mm[i]), 1), round(sum(cl$ET0_mm[i]), 1)))
mailles$empreinte <- empreinte[as.character(mailles$id_maille)]
mailles$id_climat <- ave(mailles$id_maille, mailles$empreinte, FUN = min)
groupes <- sort(unique(mailles$id_climat))
write.table(mailles[, c("id_maille", "id_climat")], file.path(don, "cropwat", paste0(ident, "_", source_cl, "_mailles_climat.csv")),
            sep = ";", row.names = FALSE, quote = FALSE)
cat(length(groupes), "climats distincts pour", nrow(mailles), "mailles ;", n_coeurs, "coeurs\n")

taches <- expand.grid(id_climat = groupes, culture = names(codes), sol = SOLS$sol, stringsAsFactors = FALSE)
if (length(a) >= 4) taches <- head(taches, as.integer(a[4]))     # essai

une_tache <- function(k) {
  tk <- taches[k, ]
  d0 <- cl[cl$id_maille == tk$id_climat, ]
  d0 <- d0[order(d0$date), ]
  s <- SOLS[SOLS$sol == tk$sol, ]
  cp <- cult[cult$crop == codes[[tk$culture]], names(cult) != "Source"]
  num <- setdiff(names(cp), c("crop", "name", "sowing_date"))
  cp[, num] <- lapply(cp[, num], function(x) as.numeric(gsub(",", ".", x)))
  cp <- tibble::as_tibble(cp)
  strat <- list(pluvial = CW_irrig_0,
                resilience = CW_irrig_fun_factory(RAW_ratio = 0.5, TAW_ratio = 0.5, apply_Dr = TRUE),
                optimisee = CW_irrig_fun_factory(RAW_ratio = 1, apply_Dr = TRUE),
                confort = CW_irrig_fun_factory(RAW_ratio = 0.5, apply_Dr = TRUE))
  avec_calendrier <- function(f, interdit) function(X, input, Dr) if (format(input$DatesR, "%m-%d") %in% interdit) 0 else f(X, input, Dr)
  cal <- list(C2 = format(seq(as.Date("2001-08-05"), as.Date("2001-08-18"), by = "day"), "%m-%d"),
              C3 = format(seq(as.Date("2001-08-01"), as.Date("2001-10-31"), by = "day"), "%m-%d"))
  plan <- list(list("pluvial", "C0", "ref"), list("resilience", "C0", "ref"), list("optimisee", "C0", "ref"),
               list("confort", "C0", "ref"), list("resilience", "C2", "ref"), list("optimisee", "C2", "ref"),
               list("confort", "C2", "ref"), list("resilience", "C3", "ref"), list("optimisee", "C3", "ref"),
               list("confort", "C3", "ref"), list("pluvial", "C0", "H2"), list("optimisee", "C0", "H2"),
               list("pluvial", "C0", "H3"), list("optimisee", "C0", "H3"))
  out <- list()
  for (p in plan) {
    d <- d0
    if (p[[3]] != "ref") {
      f <- dl[dl$id_maille == tk$id_climat & dl$horizon == p[[3]], ]
      mo <- as.integer(format(d$date, "%m"))
      d$P_mm <- d$P_mm * f$f_P[match(mo, f$mois)]
      d$ET0_mm <- d$ET0_mm * f$f_ET0[match(mo, f$mois)]
    }
    fun <- if (p[[2]] == "C0") strat[[p[[1]]]] else avec_calendrier(strat[[p[[1]]]], cal[[p[[2]]]])
    for (an in sort(unique(format(d$date, "%Y")))) {
      da <- d[format(d$date, "%Y") == an, ]
      inp <- CW_create_input(cp$crop, DatesR = da$date, ETo = da$ET0_mm, P = da$P_mm, soil_depth = s$prof, AWC = s$ru,
                             cp = cp, sowing_date = cp$sowing_date)
      sim <- CW_run_simulation(CW_create_state(Dr = 0, cw_input = inp), inp, FUN_IRRIG = fun)
      cyc <- sim[sim$isCycle == 1, ]
      if (nrow(cyc) == 0 || max(cyc$DatesR) >= max(sim$DatesR)) next      # campagne incomplete
      ete <- format(da$date, "%m") %in% sprintf("%02d", 4:9)
      out[[length(out) + 1]] <- data.frame(
        id_climat = tk$id_climat, culture = tk$culture, sol = tk$sol, strategie = p[[1]], calendrier = p[[2]],
        climat = p[[3]], annee = as.integer(an), volume_mm = round(sum(cyc$Ir), 1), nb_tours = sum(cyc$Ir > 0),
        rendement_relatif = round(as.numeric(attr(sim, "relative_yield")$relative_yield_cycle[1]), 4),
        etc_mm = round(sum(cyc$ETc), 1), etr_mm = round(sum(cyc$ETc_adj), 1),
        deficit_clim_mm = round(sum(da$ET0_mm[ete]) - sum(da$P_mm[ete]), 1),
        date_semis = format(min(cyc$DatesR)), date_recolte = format(max(cyc$DatesR)))
    }
  }
  do.call(rbind, out)
}

t0 <- Sys.time()
if (n_coeurs > 1) {
  grappe <- makeCluster(n_coeurs)
  clusterEvalQ(grappe, { .libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths())); suppressMessages(library(CropWat)) })
  clusterExport(grappe, c("taches", "cl", "dl", "cult", "codes", "SOLS"))
  res <- parLapplyLB(grappe, seq_len(nrow(taches)), une_tache)
  stopCluster(grappe)
} else {
  res <- lapply(seq_len(nrow(taches)), function(k) { r <- une_tache(k); if (k %% 10 == 0) cat(k, "/", nrow(taches), "\n"); r })
}
out <- do.call(rbind, res)
f <- file.path(don, "cropwat", paste0(ident, "_", source_cl, "_abaque_saisons.csv"))
write.table(out, f, sep = ";", row.names = FALSE, quote = FALSE)
cat("FICHIER", f, "\nLIGNES", nrow(out), "\nDUREE_MIN", round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1), "\n")
print(aggregate(cbind(volume_mm, rendement_relatif) ~ culture + strategie + calendrier + climat,
                data = out, FUN = median))
