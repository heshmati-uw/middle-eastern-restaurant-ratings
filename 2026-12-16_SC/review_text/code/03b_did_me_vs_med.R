# Step 3b. Direct ME vs MED comparison (MED restaurants as the reference group, American restaurants left out).
# Usage: Rscript 03b_did_me_vs_med.R PRIVATE_DIR      Writes ../results/did_me_vs_med.csv.
# Why: for dish, identity, religion and authenticity mentions American reviews have base rates near zero, so the
# American benchmark cannot absorb the platform-wide shift to shorter reviews for those topics. MED reviews mention
# these topics at similar rates to ME reviews, so MED is the closer comparison for the review-text outcomes.
# Model: y = restaurant FE + month FE + ME x Post_e + ME x Post_e x z + Post_e x z  [+ log(1 + words)], cluster restaurant;
# and restaurant FE + county x period FE, cluster county. z = (Trump share - 0.40) / 0.10. Associations, not causal effects.
suppressMessages({library(data.table); library(fixest)})
setFixest_estimation(fixef.rm = "infinite_coef"); setFixest_nthreads(4)
args <- commandArgs(trailingOnly = TRUE)
here <- dirname(normalizePath(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE))))
out <- file.path(dirname(here), "results")
d <- fread(file.path(args[1], "did_reviews.csv"), colClasses = list(character = c("county_fips")))[grp %in% c("ME", "MED")]
d[, `:=`(z = (trump_share - .4) / .1, lw = log1p(n_words), ME = as.numeric(grp == "ME"))]
topics <- c("me_dish", "med_dish", "no_dish", "owner_staff", "identity", "religion", "alcohol", "authenticity",
            "politics", "discrimination", "service", "price", "ambiance")
stars <- c("star1", "star5", "rating")
windows <- list(main = c("period", "pre", "postE", "postB"), long = c("period12", "pre12", "postE12", "postB12"))
tidy <- function(m, extra) { ct <- coeftable(m)
  data.table(term = rownames(ct), estimate = ct[, 1], se = ct[, 2], p = ct[, 4], N = nobs(m), extra) }
res <- list()
for (wn in names(windows)) {
  w <- windows[[wn]]; x <- d[get(w[1]) %in% w[2:4]]
  x[, `:=`(E = as.numeric(get(w[1]) == w[3]), B = as.numeric(get(w[1]) == w[4]), per = get(w[1]))]
  x[, `:=`(MEgE = ME * E, MEgEZ = ME * E * z, MEgB = ME * B, MEgBZ = ME * B * z, EZ = E * z, BZ = B * z)]
  for (y in c(topics, stars)) {
    s <- if (y %in% topics) x[has_text == TRUE] else x
    ex <- data.table(outcome = y, window = wn, n_rest_ME = s[ME == 1, uniqueN(gmap_id)], n_rest_MED = s[ME == 0, uniqueN(gmap_id)])
    rhs <- "MEgE + MEgEZ + MEgB + MEgBZ + EZ + BZ"
    res[[length(res) + 1]] <- tidy(feols(as.formula(paste(y, "~", rhs, "| gmap_id + month")), s, cluster = ~gmap_id),
                                   cbind(spec = "restaurant + month FE, cluster restaurant", ex))
    res[[length(res) + 1]] <- tidy(feols(as.formula(paste(y, "~ MEgE + MEgEZ + MEgB + MEgBZ | gmap_id + county_fips^per")), s, cluster = ~county_fips),
                                   cbind(spec = "restaurant + county x period FE, cluster county", ex))
    if (y %in% topics)
      res[[length(res) + 1]] <- tidy(feols(as.formula(paste(y, "~", rhs, "+ lw | gmap_id + month")), s, cluster = ~gmap_id),
                                     cbind(spec = "restaurant + month FE + log review length, cluster restaurant", ex))
  }
  cat("done window", wn, "\n")
}
res <- rbindlist(res); num <- names(res)[sapply(res, is.numeric)]; res[, (num) := lapply(.SD, signif, 5), .SDcols = num]
fwrite(res, file.path(out, "did_me_vs_med.csv"))
