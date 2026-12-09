# Calendrier mensuel de l'irrigation par culture (CropWat, même paramétrage que cropwat_lancer.R)
# ==============================================================================================
# Usage : Rscript outils/cropwat_calendrier.R <ident> <source_climat> [nb_mailles]
# Sortie : donnees/cropwat/<ident>_calendrier_irrigation.csv : culture;mois;part (part de l'irrigation de la campagne
#          apportée chaque mois, moyenne des mailles de plaine et coteaux et des campagnes), et colonnes par année.
# Sert au calcul de la part des prélèvements qui tombe les jours sous le DOE (outils/efficience_point_nodal.py).
.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
suppressMessages({ library(CropWat); library(dplyr) })
a <- commandArgs(trailingOnly = TRUE)
ident <- a[1]; source_cl <- a[2]; n_m <- if (length(a) >= 3) as.integer(a[3]) else 25
ici <- dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)), winslash = "/"))
don <- file.path(dirname(ici), "donnees")
mailles <- read.csv2(file.path(don, "cropwat", paste0(ident, "_mailles.csv")), dec = ".")
mailles <- mailles[mailles$ru_mm >= 60 & !grepl("MONTAGNE", mailles$pra_lib), ]   # zones irriguées (hors montagne)
set.seed(1); mailles <- mailles[sample(nrow(mailles), min(n_m, nrow(mailles))), ]
cl <- read.csv2(file.path(don, "climat", paste0(ident, "_", source_cl, ".csv")), dec = ".")
cl$date <- as.Date(cl$date)
cult <- read.csv2(file.path(don, "cropwat", "cultures_ptge.csv"), check.names = FALSE, stringsAsFactors = FALSE)
cult$sowing_date <- gsub("_", "-", cult$sowing_date)
codes <- c(MIS = "PTGE-MAIZE", SOJ = "PTGE-SOYBEAN", SOG = "PTGE-SORGHUM")
irrig_rfu <- CW_irrig_fun_factory(RAW_ratio = 1, apply_Dr = TRUE)
res <- list()
for (i in seq_len(nrow(mailles))) {
  m <- mailles[i, ]
  d <- cl[cl$id_maille == m$id_maille, ]; d <- d[order(d$date), ]
  d <- d[format(d$date, "%m-%d") >= "03-01" & format(d$date, "%m-%d") <= "10-15", ]
  d$P_mm[is.na(d$P_mm)] <- 0; d$ET0_mm[is.na(d$ET0_mm)] <- 0
  for (rpg in names(codes)) {
    cp <- cult[cult$crop == codes[[rpg]], names(cult) != "Source"]
    num <- setdiff(names(cp), c("crop", "name", "sowing_date"))
    cp[, num] <- lapply(cp[, num], function(x) as.numeric(gsub(",", ".", x)))
    cp <- tibble::as_tibble(cp)
    for (an in sort(unique(format(d$date, "%Y")))) {
      da <- d[format(d$date, "%Y") == an, ]
      inp <- CW_create_input(cp$crop, DatesR = da$date, ETo = da$ET0_mm, P = da$P_mm, soil_depth = m$prof_m, AWC = m$ru_mm,
                             cp = cp, sowing_date = cp$sowing_date)
      out <- CW_run_simulation(CW_create_state(Dr = 0, cw_input = inp), inp, FUN_IRRIG = irrig_rfu)
      if (sum(out$Ir) <= 0) next
      mo <- tapply(out$Ir, as.integer(format(out$DatesR, "%m")), sum)
      res[[length(res) + 1]] <- data.frame(id_maille = m$id_maille, culture = rpg, annee = as.integer(an),
                                           mois = as.integer(names(mo)), ir_mm = as.numeric(mo))
    }
  }
}
out <- do.call(rbind, res)
tot <- out %>% group_by(id_maille, culture, annee) %>% mutate(part = ir_mm / sum(ir_mm)) %>% ungroup()
cal <- tot %>% group_by(culture, mois) %>% summarise(part = sum(part), .groups = "drop") %>%
  group_by(culture) %>% mutate(part = round(part / sum(part), 4)) %>% ungroup()
f <- file.path(don, "cropwat", paste0(ident, "_calendrier_irrigation.csv"))
write.table(cal, f, sep = ";", row.names = FALSE, quote = FALSE)
cat("FICHIER", f, "\n"); print(as.data.frame(cal))
