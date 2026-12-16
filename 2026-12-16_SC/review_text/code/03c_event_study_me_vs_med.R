# Step 3c. Pre-trend check: quarterly event study, ME vs MED (MED as reference), 2015Q1-2018Q4.
# Usage: Rscript 03c_event_study_me_vs_med.R PRIVATE_DIR      Writes ../results/event_study_me_vs_med.csv.
# y = restaurant FE + month FE + sum_q ME x 1[quarter q], omitted quarter 2016Q3 (the last full quarter before the
# election). Reviews with text for topics, all reviews for stars. SEs clustered by restaurant. Associations only.
suppressMessages({library(data.table); library(fixest)})
setFixest_estimation(fixef.rm = "infinite_coef"); setFixest_nthreads(4)
args <- commandArgs(trailingOnly = TRUE)
here <- dirname(normalizePath(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE))))
out <- file.path(dirname(here), "results")
d <- fread(file.path(args[1], "did_reviews.csv"), select = c("gmap_id", "grp", "month", "has_text", "me_dish", "med_dish",
            "identity", "religion", "authenticity", "owner_staff", "price", "service", "star1", "star5", "rating"))[grp %in% c("ME", "MED")]
d[, ME := as.numeric(grp == "ME")]
d[, q := paste0(substr(month, 1, 4), "Q", (as.integer(substr(month, 6, 7)) - 1) %/% 3 + 1)]
res <- list()
for (y in c("me_dish", "med_dish", "identity", "religion", "authenticity", "owner_staff", "price", "service", "star1", "star5", "rating")) {
  s <- if (y %in% c("star1", "star5", "rating")) d else d[has_text == TRUE]
  m <- feols(as.formula(paste(y, "~ i(q, ME, ref = '2016Q3') | gmap_id + month")), s, cluster = ~gmap_id)
  ct <- coeftable(m)
  res[[y]] <- data.table(outcome = y, quarter = sub("q::(.*):ME", "\\1", rownames(ct)), estimate = ct[, 1], se = ct[, 2], p = ct[, 4], N = nobs(m))
}
res <- rbindlist(res); res[, c("estimate", "se", "p") := lapply(.SD, signif, 4), .SDcols = c("estimate", "se", "p")]
fwrite(res, file.path(out, "event_study_me_vs_med.csv"))
