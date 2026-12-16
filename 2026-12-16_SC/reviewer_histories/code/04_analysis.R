# Step 4. Who reviews vs how they write: composition, within-reviewer DiD, decomposition, local and prior-ME splits.
# Usage: Rscript 04_analysis.R PRIVATE_RH ; writes aggregate tables to ../results (no reviewer ids, no text).
suppressMessages({library(data.table); library(fixest)})
setFixest_estimation(fixef.rm = "infinite_coef"); setFixest_nthreads(4)
a <- commandArgs(TRUE); priv <- if (length(a)) a[1] else "/home/claude/private_rh"
here <- dirname(normalizePath(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE))))
out <- file.path(dirname(here), "results"); dir.create(out, FALSE)
d <- fread(file.path(priv, "rh_reviews.csv"), colClasses = list(character = c("uh", "gmap_id", "county_fips", "home_fips")))
d <- d[!is.na(trump_share) & !is.na(incumbent)]
d[, ME := as.integer(grp == "ME")][, Z := (trump_share - .4) / .1]
TOPICS <- c("identity", "me_dish", "service", "price")

## 1. Composition: incumbent shares and topic rates by incumbency, group and period
comp <- rbindlist(lapply(list(c("period", "pre", "postE", "postB"), c("period12", "pre12", "postE12", "postB12")), function(w) {
  x <- d[get(w[1]) %in% w[-1]]; x[, per := get(w[1])]
  r <- x[, .(reviews = .N, reviewers = uniqueN(uh), share_incumbent_reviews = mean(incumbent),
             share_incumbent_reviewers = uniqueN(uh[incumbent]) / uniqueN(uh)), by = .(grp, per)]
  t <- x[has_text == TRUE, c(list(text_reviews = .N), lapply(.SD, mean)), by = .(grp, per, incumbent), .SDcols = TOPICS]
  t <- dcast(t, grp + per ~ incumbent, value.var = c("text_reviews", TOPICS))
  setnames(t, gsub("_FALSE$", "_new", gsub("_TRUE$", "_incumbent", names(t))))
  merge(r, t, by = c("grp", "per"))[, window := w[1]]
}))
comp[, per := factor(per, c("pre", "postE", "postB", "pre12", "postE12", "postB12"))]; setorder(comp, window, grp, per)
fwrite(comp, file.path(out, "composition.csv"))

## 2. Within-reviewer DiD (ME vs MED), text reviews
did_vars <- function(x, ps) {
  x[, E := as.integer(per == ps[2])][, B := as.integer(per == ps[3])]
  x[, `:=`(MEgE = ME * E, MEgB = ME * B, EZ = E * Z, BZ = B * Z, MEgEZ = ME * E * Z, MEgBZ = ME * B * Z)]
  x
}
tidy <- function(m, lab, topic, win, sample) {
  ct <- coeftable(m); k <- intersect(c("MEgE", "MEgB", "MEgBZ"), rownames(ct))
  data.table(topic = topic, window = win, sample = sample, model = lab, term = k, estimate = ct[k, 1], se = ct[k, 2], p = ct[k, 4],
             n = nobs(m), reviewers = if ("uh" %in% names(m$fixef_id)) length(unique(m$fixef_id$uh)) else NA_integer_)
}
res <- list(); dec <- list()
for (w in list(c("period", "pre", "postE", "postB"), c("period12", "pre12", "postE12", "postB12"))) {
  x <- d[get(w[1]) %in% w[-1] & has_text == TRUE]; x[, per := get(w[1])]; x <- did_vars(x, w[-1])
  x[, `:=`(has_pre = any(per == w[2]), has_post = any(per != w[2])), by = uh]
  st <- x[has_pre & has_post]
  for (tp in TOPICS) {
    f0 <- as.formula(paste(tp, "~ MEgE + MEgEZ + MEgB + MEgBZ + EZ + BZ | gmap_id + month"))
    f1 <- as.formula(paste(tp, "~ MEgE + MEgB | gmap_id + month"))
    fu <- as.formula(paste(tp, "~ ME + MEgE + MEgB | uh + month"))
    fur <- as.formula(paste(tp, "~ MEgE + MEgB | uh + gmap_id + month"))
    res[[length(res) + 1]] <- tidy(feols(f0, x, cluster = ~gmap_id), "pooled, Trump terms (paper spec)", tp, w[1], "all text reviews")
    res[[length(res) + 1]] <- tidy(feols(f1, x, cluster = ~gmap_id), "pooled", tp, w[1], "all text reviews")
    res[[length(res) + 1]] <- tidy(feols(f1, x[incumbent == TRUE], cluster = ~gmap_id), "pooled", tp, w[1], "incumbents")
    res[[length(res) + 1]] <- tidy(feols(f1, st, cluster = ~gmap_id), "pooled", tp, w[1], "stayers (pre and post)")
    res[[length(res) + 1]] <- tidy(feols(fu, st, cluster = ~gmap_id), "reviewer + month FE", tp, w[1], "stayers (pre and post)")
    res[[length(res) + 1]] <- tidy(feols(fur, st, cluster = ~gmap_id), "reviewer + restaurant + month FE", tp, w[1], "stayers (pre and post)")
    res[[length(res) + 1]] <- tidy(feols(fur, st, cluster = ~uh), "reviewer + restaurant + month FE, clustered by reviewer", tp, w[1], "stayers (pre and post)")
    ## 3. Decomposition of each group's change pre -> post (all pre reviewers are incumbents by definition):
    ##    change = (m_inc_post - m_pre)                     incumbents' change
    ##           + (1 - s_inc) * (m_new_post - m_inc_post)   composition: new reviewers' share times their gap to incumbents
    ##    ME minus MED gives the DiD version of each part.
    for (p in w[3:4]) {
      g <- x[per %in% c(w[2], p), .(m_pre = mean(get(tp)[per == w[2]]), s_inc = mean(incumbent[per == p]),
                                     m_inc = mean(get(tp)[per == p & incumbent]), m_new = mean(get(tp)[per == p & !incumbent])), by = grp]
      g[, `:=`(total = s_inc * m_inc + (1 - s_inc) * m_new - m_pre, incumbents_change = m_inc - m_pre, composition = (1 - s_inc) * (m_new - m_inc))]
      dec[[length(dec) + 1]] <- g[, .(topic = tp, window = w[1], post = p, grp, m_pre, s_inc, m_inc, m_new, total, incumbents_change, composition)]
    }
  }
}
res <- rbindlist(res); fwrite(res, file.path(out, "did_within_reviewer.csv"))
dec <- rbindlist(dec)
dd <- dcast(melt(dec, id.vars = c("topic", "window", "post", "grp")), topic + window + post + variable ~ grp)[, ME_minus_MED := ME - MED]
fwrite(dd, file.path(out, "decomposition.csv"))

## 3b. Restaurant-cluster bootstrap SEs for the ME minus MED decomposition (identity, both windows, postB)
set.seed(20261216)
boot_dec <- function(x, p0, p1, tp, reps = 200) {
  x <- x[per %in% c(p0, p1)]; ids <- unique(x$gmap_id); setkey(x, gmap_id)
  f <- function(z) { g <- z[, .(m_pre = mean(get(tp)[per == p0]), s_inc = mean(incumbent[per == p1]), m_inc = mean(get(tp)[per == p1 & incumbent]),
                                m_new = mean(get(tp)[per == p1 & !incumbent])), by = grp]
    g[, `:=`(total = s_inc * m_inc + (1 - s_inc) * m_new - m_pre, inc = m_inc - m_pre, comp = (1 - s_inc) * (m_new - m_inc))]
    unlist(g[grp == "ME", .(total, inc, comp)]) - unlist(g[grp == "MED", .(total, inc, comp)]) }
  B <- t(replicate(reps, { s <- sample(ids, length(ids), TRUE); f(x[J(s), allow.cartesian = TRUE]) }))
  data.table(part = c("total", "incumbents_change", "composition"), estimate = f(x), boot_se = apply(B, 2, sd))
}
bd <- rbindlist(lapply(list(c("period", "pre", "postB"), c("period12", "pre12", "postB12")), function(w) {
  x <- d[get(w[1]) %in% w[-1] & has_text == TRUE]; x[, per := get(w[1])]
  rbindlist(lapply(TOPICS, function(tp) boot_dec(x, w[2], w[3], tp)[, `:=`(topic = tp, window = w[1])]))
}))
fwrite(bd, file.path(out, "decomposition_boot.csv"))

## 4. Local vs nonlocal and prior ME experience (long window, text reviews, identity and the other topics)
x <- d[period12 != "" & has_text == TRUE]; x[, per := period12]; x <- did_vars(x, c("pre12", "postE12", "postB12"))
sp <- list()
for (tp in TOPICS) {
  xl <- x[!is.na(local)]
  m <- feols(as.formula(paste(tp, "~ MEgE + MEgB + i(local, ME, ref = 0) + i(local, MEgE, ref = 0) + i(local, MEgB, ref = 0) + i(local, E, ref = 0) + i(local, B, ref = 0) + local | gmap_id + month")), xl, cluster = ~gmap_id)
  ct <- coeftable(m); sp[[length(sp) + 1]] <- data.table(topic = tp, split = "local (restaurant in reviewer's home county)", term = rownames(ct), ct[, c(1, 2, 4)], n = nobs(m))
  m <- feols(as.formula(paste(tp, "~ MEgE + MEgEZ + MEgB + MEgBZ + EZ + BZ | gmap_id + month")), xl[local == 1], cluster = ~gmap_id)
  ct <- coeftable(m); sp[[length(sp) + 1]] <- data.table(topic = tp, split = "locals only, Trump terms", term = rownames(ct), ct[, c(1, 2, 4)], n = nobs(m))
  m <- feols(as.formula(paste(tp, "~ MEgE + MEgEZ + MEgB + MEgBZ + EZ + BZ | gmap_id + month")), xl[local == 0], cluster = ~gmap_id)
  ct <- coeftable(m); sp[[length(sp) + 1]] <- data.table(topic = tp, split = "nonlocals only, Trump terms", term = rownames(ct), ct[, c(1, 2, 4)], n = nobs(m))
  xi <- x[incumbent == TRUE]
  m <- feols(as.formula(paste(tp, "~ MEgE + MEgB + i(prior_me_pre12, ME, ref = FALSE) + i(prior_me_pre12, MEgE, ref = FALSE) + i(prior_me_pre12, MEgB, ref = FALSE) + i(prior_me_pre12, E, ref = FALSE) + i(prior_me_pre12, B, ref = FALSE) + prior_me_pre12 | gmap_id + month")), xi, cluster = ~gmap_id)
  ct <- coeftable(m); sp[[length(sp) + 1]] <- data.table(topic = tp, split = "prior ME experience before Nov 2015 (incumbents only)", term = rownames(ct), ct[, c(1, 2, 4)], n = nobs(m))
}
sp <- rbindlist(sp); setnames(sp, c("topic", "split", "term", "estimate", "se", "p", "n")); fwrite(sp, file.path(out, "did_local_prior.csv"))
sz <- x[, .(text_reviews = .N, reviewers = uniqueN(uh), with_home_county = mean(!is.na(local)), local_share = mean(local, na.rm = TRUE),
            prior_me_pre12_share_incumbents = mean(prior_me_pre12[incumbent])), by = .(grp, per)]
fwrite(sz, file.path(out, "local_prior_sizes.csv"))
cat("done\n")
