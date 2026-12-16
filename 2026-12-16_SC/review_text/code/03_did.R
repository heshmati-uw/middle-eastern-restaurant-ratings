# Step 3. Review-level difference-in-differences for topic mentions and star shares.
# Usage: Rscript 03_did.R PRIVATE_DIR
# Reads PRIVATE_DIR/did_reviews.csv (from 02_build_panel.py). Writes ../results/did_gap.csv and ../results/did_own_change.csv.
#
# Gap model (mirrors Table 5, with American restaurants as the reference group):
#   y = restaurant FE + month FE + ME x Post_e + ME x Post_e x z + MED x Post_e + MED x Post_e x z + Post_e x z,
#   e in {after election, after travel ban}; z = (county Trump share - 0.40) / 0.10, so the x z terms are per 10 points of
#   Trump share and the main terms are the change at a 40% Trump share. SEs clustered by restaurant.
#   Robustness: restaurant FE + county x period FE (as in Table 5), SEs clustered by county; and the main model plus
#   log(1 + words in the review), since Google reviews got much shorter over 2016-2018 and shorter reviews mention fewer topics.
# Own-change model (feedback item 9, each group separately): y = restaurant FE + Post_e + Post_e x z, by group,
#   with no time controls, so it shows each group's own within-restaurant change (seasonality and platform trends included).
# Topic outcomes use reviews with text; star outcomes use all reviews. Linear probability models; coefficients are
# associations, not causal effects.
suppressMessages({library(data.table); library(fixest)})
setFixest_estimation(fixef.rm = "infinite_coef")   # same setting used to reproduce Table 5 with fixest >= 0.13
setFixest_nthreads(4)
args <- commandArgs(trailingOnly = TRUE)
here <- dirname(normalizePath(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE))))
out <- file.path(dirname(here), "results")
d <- fread(file.path(args[1], "did_reviews.csv"), colClasses = list(character = c("county_fips")))
d[, `:=`(z = (trump_share - .4) / .1, lw = log1p(n_words))]
d[, `:=`(ME = as.numeric(grp == "ME"), MD = as.numeric(grp == "MED"))]
topics <- c("me_dish", "med_dish", "no_dish", "owner_staff", "identity", "religion", "alcohol", "authenticity",
            "politics", "discrimination", "service", "price", "ambiance")
stars <- c("star1", "star5", "rating")
windows <- list(main = c("period", "pre", "postE", "postB"), long = c("period12", "pre12", "postE12", "postB12"))

tidy <- function(m, extra) {
  ct <- coeftable(m)
  data.table(term = rownames(ct), estimate = ct[, 1], se = ct[, 2], p = ct[, 4], N = nobs(m), extra)
}
gap <- list(); own <- list()
for (wn in names(windows)) {
  w <- windows[[wn]]
  x <- d[get(w[1]) %in% w[2:4]]
  x[, `:=`(E = as.numeric(get(w[1]) == w[3]), B = as.numeric(get(w[1]) == w[4]), per = get(w[1]))]
  x[, `:=`(MEgE = ME * E, MEgEZ = ME * E * z, MEgB = ME * B, MEgBZ = ME * B * z,
           MDgE = MD * E, MDgEZ = MD * E * z, MDgB = MD * B, MDgBZ = MD * B * z, EZ = E * z, BZ = B * z)]
  for (y in c(topics, stars)) {
    s <- if (y %in% topics) x[has_text == TRUE] else x
    pre <- s[per == w[2], .(pre_mean = mean(get(y)), n_rest = uniqueN(gmap_id)), by = grp]
    ex <- data.table(outcome = y, window = wn, pre_mean_ME = pre[grp == "ME", pre_mean], pre_mean_MED = pre[grp == "MED", pre_mean],
                     pre_mean_AM = pre[grp == "AM", pre_mean], n_rest_ME = s[ME == 1, uniqueN(gmap_id)],
                     n_rest_MED = s[MD == 1, uniqueN(gmap_id)], n_rest_AM = s[ME + MD == 0, uniqueN(gmap_id)])
    f1 <- as.formula(paste(y, "~ MEgE + MEgEZ + MEgB + MEgBZ + MDgE + MDgEZ + MDgB + MDgBZ + EZ + BZ | gmap_id + month"))
    f2 <- as.formula(paste(y, "~ MEgE + MEgEZ + MEgB + MEgBZ + MDgE + MDgEZ + MDgB + MDgBZ | gmap_id + county_fips^per"))
    gap[[length(gap) + 1]] <- tidy(feols(f1, s, cluster = ~gmap_id), cbind(spec = "restaurant + month FE, cluster restaurant", ex))
    gap[[length(gap) + 1]] <- tidy(feols(f2, s, cluster = ~county_fips), cbind(spec = "restaurant + county x period FE, cluster county", ex))
    if (y %in% topics) {
      f3 <- as.formula(paste(y, "~ MEgE + MEgEZ + MEgB + MEgBZ + MDgE + MDgEZ + MDgB + MDgBZ + EZ + BZ + lw | gmap_id + month"))
      gap[[length(gap) + 1]] <- tidy(feols(f3, s, cluster = ~gmap_id), cbind(spec = "restaurant + month FE + log review length, cluster restaurant", ex))
    }
    for (g in c("ME", "MED", "AM")) {
      sg <- s[grp == g]
      m <- feols(as.formula(paste(y, "~ E + B + EZ + BZ | gmap_id")), sg, cluster = ~gmap_id)
      own[[length(own) + 1]] <- tidy(m, data.table(outcome = y, window = wn, group = g, spec = "restaurant FE", pre_mean = pre[grp == g, pre_mean],
                                                    n_rest = sg[, uniqueN(gmap_id)]))
      if (y %in% topics) {
        m <- feols(as.formula(paste(y, "~ E + B + EZ + BZ + lw | gmap_id")), sg, cluster = ~gmap_id)
        own[[length(own) + 1]] <- tidy(m, data.table(outcome = y, window = wn, group = g, spec = "restaurant FE + log review length",
                                                      pre_mean = pre[grp == g, pre_mean], n_rest = sg[, uniqueN(gmap_id)]))
      }
    }
  }
  cat("done window", wn, "\n")
}
gap <- rbindlist(gap); own <- rbindlist(own)
num <- names(gap)[sapply(gap, is.numeric)]; gap[, (num) := lapply(.SD, signif, 5), .SDcols = num]
num <- names(own)[sapply(own, is.numeric)]; own[, (num) := lapply(.SD, signif, 5), .SDcols = num]
fwrite(gap, file.path(out, "did_gap.csv")); fwrite(own, file.path(out, "did_own_change.csv"))
