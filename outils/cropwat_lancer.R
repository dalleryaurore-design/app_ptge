# Bilan hydrique CropWat (package R CropWat, INRAE UMR G-EAU, méthode FAO-56) par maille et par culture
# =====================================================================================================
# Usage : Rscript outils/cropwat_lancer.R <ident> <source_climat: openmeteo|sim2> [nb_mailles_test]
# Entrées (donnees/) :
#   cropwat/<ident>_mailles.csv          réserve utile (mm) et profondeur du sol (m) par maille (cropwat_preparer.py)
#   climat/<ident>_<source>.csv          pluie et ET0 journalières par maille (climat.py)
#   cropwat/cultures_ptge.csv            paramètres de cultures (FAO, dates de semis du Sud-Ouest À VALIDER)
# Sortie : cropwat/<ident>_<source>_resultats.csv, une ligne par maille × culture × campagne :
#   besoin_mm      irrigation nette au champ (pas de restriction, pas de pertes) ; irrigation déclenchée quand
#                  l'épuisement atteint la RFU (RAW), dose qui ramène le sol à la capacité au champ
#   etc_mm         ETc maximale du cycle ; etc_sec_mm : ETc réelle sans irrigation
#   rdt_rel_sec    rendement relatif sans irrigation (FAO-33/66 : 1 − Ky (1 − ETa/ETc)) = Y0 / Ymax
#   rdt_rel_irr    rendement relatif avec la conduite simulée (contrôle : proche de 1)
.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
suppressMessages({ library(CropWat); library(dplyr) })

a <- commandArgs(trailingOnly = TRUE)
ident <- a[1]; source_cl <- a[2]; n_test <- if (length(a) >= 3) as.integer(a[3]) else NA
ici <- dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)), winslash = "/"))
don <- file.path(dirname(ici), "donnees")

mailles <- read.csv2(file.path(don, "cropwat", paste0(ident, "_mailles.csv")), dec = ".")
if (!is.na(n_test)) mailles <- head(mailles, n_test)
cl <- read.csv2(file.path(don, "climat", paste0(ident, "_", source_cl, ".csv")), dec = ".")
cl$date <- as.Date(cl$date)
cult <- read.csv2(file.path(don, "cropwat", "cultures_ptge.csv"), check.names = FALSE, stringsAsFactors = FALSE)
cult$sowing_date <- gsub("_", "-", cult$sowing_date)
codes <- c(MIS = "PTGE-MAIZE", SOJ = "PTGE-SOYBEAN", SOG = "PTGE-SORGHUM", TRN = "PTGE-SUNFLOWER")
irrig_rfu <- CW_irrig_fun_factory(RAW_ratio = 1, apply_Dr = TRUE)

# Une campagne par année : du 1er mars au 15 octobre, sol à la capacité au champ le 1er mars (Dr = 0,
# recharge hivernale supposée complète : hypothèse classique dans le Sud-Ouest, à valider)
bilan_annee <- function(cp, d, ru, prof, fun) {
  inp <- CW_create_input(cp$crop, DatesR = d$date, ETo = d$ET0_mm, P = d$P_mm, soil_depth = prof, AWC = ru,
                         cp = cp, sowing_date = cp$sowing_date)
  out <- CW_run_simulation(CW_create_state(Dr = 0, cw_input = inp), inp, FUN_IRRIG = fun)
  cyc <- out[out$isCycle == 1, ]
  if (nrow(cyc) == 0) return(NULL)
  ry <- attr(out, "relative_yield")
  data.frame(Ir = sum(cyc$Ir), ETc = sum(cyc$ETc), ETa = sum(cyc$ETc_adj), debut = min(cyc$DatesR), fin = max(cyc$DatesR),
             complet = max(cyc$DatesR) < max(out$DatesR),     # récolte avant la fin de la saison simulée
             ry = as.numeric(ry$relative_yield_cycle[1]))
}
bilan <- function(cp, d, ru, prof, fun) {
  ans <- sort(unique(format(d$date, "%Y")))
  do.call(rbind, lapply(ans, function(an) {
    r <- bilan_annee(cp, d[format(d$date, "%Y") == an, ], ru, prof, fun)
    if (is.null(r)) NULL else cbind(cycle_id = as.integer(an), r)
  }))
}

t0 <- Sys.time(); res <- list()
for (i in seq_len(nrow(mailles))) {
  m <- mailles[i, ]
  d <- cl[cl$id_maille == m$id_maille, ]
  d <- d[order(d$date), ]
  d <- d[format(d$date, "%m-%d") >= "03-01" & format(d$date, "%m-%d") <= "10-15", ]
  d$P_mm[is.na(d$P_mm)] <- 0
  d$ET0_mm[is.na(d$ET0_mm)] <- 0
  for (rpg in names(codes)) {
    cp <- cult[cult$crop == codes[[rpg]], names(cult) != "Source"]
    cp[, setdiff(names(cp), c("crop", "name", "sowing_date"))] <-
      lapply(cp[, setdiff(names(cp), c("crop", "name", "sowing_date"))], function(x) as.numeric(gsub(",", ".", x)))
    cp <- tibble::as_tibble(cp)
    irr <- bilan(cp, d, m$ru_mm, m$prof_m, irrig_rfu)
    sec <- bilan(cp, d, m$ru_mm, m$prof_m, CW_irrig_0)
    res[[length(res) + 1]] <- data.frame(
      id_maille = m$id_maille, culture = rpg, annee = irr$cycle_id,
      semis = format(irr$debut), recolte = format(irr$fin),
      besoin_mm = round(irr$Ir, 1), etc_mm = round(irr$ETc, 1),
      etc_sec_mm = round(sec$ETa[match(irr$cycle_id, sec$cycle_id)], 1),
      rdt_rel_sec = round(sec$ry[match(irr$cycle_id, sec$cycle_id)], 3),
      rdt_rel_irr = round(irr$ry, 3), cycle_complet = irr$complet)
  }
  if (i %% 10 == 0) cat(i, "/", nrow(mailles), "mailles,", round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1), "min\n")
}
out <- do.call(rbind, res)
# campagnes complètes seulement (semis dans la période simulée et récolte avant la fin des données)
out <- out[!is.na(out$besoin_mm), ]
f <- file.path(don, "cropwat", paste0(ident, "_", source_cl, "_resultats.csv"))
write.table(out, f, sep = ";", row.names = FALSE, quote = FALSE)
cat("FICHIER", f, "\nLIGNES", nrow(out), "\nDUREE_MIN", round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1), "\n")
print(out %>% group_by(culture) %>% summarise(besoin_median = median(besoin_mm), rdt_sec_median = median(rdt_rel_sec),
                                              rdt_irr_min = min(rdt_rel_irr), n = n()))
