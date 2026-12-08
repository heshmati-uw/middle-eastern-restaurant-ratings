# Two views of the positioning gap in the final five-dish restaurant cohort.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2)
folder <- args[[1]]
if (dir.exists(".r-library")) .libPaths(c(normalizePath(".r-library"), .libPaths()))

county_vote_shares <- function(path) {
    returns <- read.csv(path)
    returns <- returns[returns$year == 2016 & !is.na(returns$FIPS), ]
    returns$FIPS[returns$FIPS == 36000] <- 29095
    total <- with(returns, tapply(candidatevotes, FIPS, sum, na.rm = TRUE))
    trump <- with(returns[returns$candidate == "Donald Trump", ], tapply(candidatevotes, FIPS, sum, na.rm = TRUE))
    valid <- intersect(names(total[total > 0]), names(trump))
    trump[valid] / total[valid]
}

blocks <- read.csv(file.path(folder, "restaurant_six_week_blocks.csv"))
date_blocks <- unique(blocks[c("block", "start", "end", "midpoint", "days")])
date_blocks <- date_blocks[order(date_blocks$block), ]
stopifnot(identical(date_blocks$block, -3:2), identical(date_blocks$days, c(38L, 42L, 42L, 42L, 38L, 42L)))
stopifnot(length(unique(blocks$restaurant)) == 1741, length(unique(blocks$county)) == 336,
          sum(blocks$reviews) == 62164)
blocks$vote_share <- as.numeric(county_vote_shares(args[[2]])[as.character(blocks$county)])
stopifnot(!anyNA(blocks$vote_share), all(blocks$reviews > 0))
blocks$vote10 <- (blocks$vote_share - .4) * 10
blocks$wpme <- as.integer(blocks$group == "WPME")
blocks$wpme_vote <- blocks$wpme * blocks$vote10
blocks$log_reviews <- log(blocks$reviews)
blocks$majority <- blocks$vote_share > .5
blocks$weight <- 1 / ave(rep(1, nrow(blocks)), blocks$restaurant, FUN = length)
stopifnot(all(abs(tapply(blocks$weight, blocks$restaurant, sum) - 1) < 1e-12))

contrast_table <- function(beta, v, contrast, df) {
    estimate <- drop(contrast %*% beta)
    se <- sqrt(rowSums((contrast %*% v) * contrast))
    critical <- qt(.975, df)
    data.frame(estimate, se, low = estimate - critical * se, high = estimate + critical * se,
               p = 2 * pt(-abs(estimate / se), df))
}

run_event_study <- function(d, label, continuous = FALSE) {
    rhs <- if (continuous) {
        mean_rating ~ i(block, wpme, ref = -1) + i(block, vote10, ref = -1) +
            i(block, wpme_vote, ref = -1) + log_reviews | restaurant + block
    } else {
        mean_rating ~ i(block, wpme, ref = -1) + log_reviews | restaurant + block
    }
    fit <- fixest::feols(rhs, data = d, weights = ~weight, vcov = ~county,
                         ssc = fixest::ssc(K.fixef = "nonnested", t.df = "min"), notes = FALSE)
    stopifnot(nobs(fit) == nrow(d), length(fit$collin.var) == 0)
    dates <- date_blocks
    keep <- dates$block != -1
    pre <- dates$block < 0
    term <- if (continuous) "wpme_vote" else "wpme"
    terms <- paste0("block::", dates$block[keep], ":", term)
    beta <- coef(fit)[terms]
    v <- vcov(fit)[terms, terms, drop = FALSE]
    g <- length(unique(d$county))
    basis <- matrix(0, nrow = nrow(dates), ncol = length(terms))
    basis[keep, ] <- diag(length(terms))
    # Subtract the mean of the three pre-election estimates, including the omitted block.
    contrasts <- sweep(basis, 2, colMeans(basis[pre, , drop = FALSE]))
    stopifnot(all(abs(colMeans(contrasts[pre, , drop = FALSE])) < 1e-12))
    plotted <- contrast_table(beta, v, contrasts, g - 1)
    stopifnot(abs(mean(plotted$estimate[pre])) < 1e-12)
    counts <- table(d$block, d$group)
    sample <- d[!duplicated(d$restaurant), ]
    dates$ME <- unname(counts[as.character(dates$block), "ME"])
    dates$WPME <- unname(counts[as.character(dates$block), "WPME"])
    dates$reviews <- as.numeric(tapply(d$reviews, d$block, sum)[as.character(dates$block)])
    # Equality of the three pre estimates is equivalent to these two reference contrasts being zero.
    leads <- dates$block[keep] < 0
    b <- beta[leads]
    f <- drop(crossprod(b, solve(v[leads, leads, drop = FALSE], b))) / length(b)
    p <- pf(f, length(b), g - 1, lower.tail = FALSE)
    regimes <- list("Election to ban" = dates$block %in% 0:1, "After ban" = dates$block >= 2)
    averages <- do.call(rbind, lapply(regimes, function(select) {
        w <- dates$days * select
        contrast_table(beta, v, matrix(drop(crossprod(w / sum(w), contrasts)), nrow = 1), g - 1)
    }))
    profiles <- NULL
    if (continuous) {
        profile_terms <- c(paste0("block::", dates$block[keep], ":wpme"), terms)
        profile_beta <- coef(fit)[profile_terms]
        profile_v <- vcov(fit)[profile_terms, profile_terms, drop = FALSE]
        profiles <- do.call(rbind, lapply(c(75, 50, 25), function(share) {
            # At a fixed vote share, the WPME effect is its main term plus its vote-share interaction.
            share10 <- (share - 40) / 10
            design <- cbind(contrasts, share10 * contrasts)
            estimate <- contrast_table(profile_beta, profile_v, design, g - 1)
            stopifnot(abs(mean(estimate$estimate[pre])) < 1e-12)
            cbind(model = paste0(share, "% Trump vote share"), vote_share_pct = share, dates, estimate)
        }))
    }
    list(points = cbind(model = label, dates, plotted), profiles = profiles,
         test = data.frame(model = label, ME = sum(sample$group == "ME"), WPME = sum(sample$group == "WPME"),
                           counties = g, reviews = sum(d$reviews), pre_df = length(b), pre_F = f, pre_joint_p = p),
         post = cbind(model = label, period = names(regimes), averages))
}

models <- list(
    run_event_study(blocks[blocks$majority, ], "Trump-majority counties"),
    run_event_study(blocks[!blocks$majority, ], "Other counties"),
    run_event_study(blocks, "Continuous Trump share", continuous = TRUE)
)
points <- do.call(rbind, lapply(models, `[[`, "points"))
tests <- do.call(rbind, lapply(models, `[[`, "test"))
post <- do.call(rbind, lapply(models, `[[`, "post"))
profiles <- models[[3]]$profiles
write.csv(points, file.path(folder, "six_week_pretrend_estimates.csv"), row.names = FALSE)
write.csv(profiles, file.path(folder, "six_week_gap_at_selected_vote_shares.csv"), row.names = FALSE)
write.csv(tests, file.path(folder, "six_week_joint_pretrend_tests.csv"), row.names = FALSE)
write.csv(post, file.path(folder, "six_week_post_period_averages.csv"), row.names = FALSE)

maroon <- "#7A2038"
gold <- "#96701E"
gray <- "#4F555A"
muted <- "#4A4746"
election <- as.Date("2016-11-08")
ban <- as.Date("2017-01-27")
pretty_p <- function(p) ifelse(p < .001, "< .001", paste("=", sub("^0", "", sprintf("%.3f", p))))

draw_pretrends <- function(file, split, standalone = TRUE, error_bars = TRUE) {
    d <- if (split) points[points$model %in% tests$model[1:2], ] else profiles
    labels <- unique(d$model)
    dates <- as.Date(d$midpoint)
    dots <- seq(as.Date("2016-08-01"), as.Date("2017-03-01"), by = "month")
    cols <- if (split) c(maroon, gray) else c(maroon, gold, gray)
    symbols <- if (split) c(16, 15) else c(16, 17, 15)
    offsets <- if (!error_bars) rep(0, length(labels)) else if (split) c(1.8, -1.8) else c(3.2, 0, -3.2)
    y_title <- "Change in WPME\u2212ME rating gap (stars)"
    lim <- c(-.30, .36)
    ticks <- seq(-.3, .3, by = .1)
    clipped <- any(d$low < lim[1] | d$high > lim[2])
    png(file, width = if (standalone) 10.5 else 8.6, height = if (standalone) 5.7 else 5.0,
        units = "in", res = 240, pointsize = 13, bg = "white", type = "cairo")
    on.exit(dev.off())
    par(family = "sans", las = 1, bty = "l", tcl = -.24, mgp = c(2.75, .61, 0),
        mar = if (standalone) c(6.1, 5.8, 5.8, .95) else c(3.7, 5.5, if (error_bars) 1.9 else .55, .95),
        col.axis = muted, col.lab = muted, fg = "#5C5653", cex.lab = .95)
    limits <- as.Date(c(date_blocks$start[1], tail(date_blocks$end, 1))) - c(0, 1)
    plot(dates, d$estimate, type = "n", xlim = limits, ylim = lim,
         xaxt = "n", yaxt = "n", yaxs = "i", xlab = "Block midpoint", ylab = "")
    mtext(y_title, side = 2, line = 3.25, las = 0, col = muted, cex = .86)
    axis.Date(1, at = dots, format = if (standalone) "%b %Y" else "%b", cex.axis = .83)
    axis(2, at = ticks, labels = sprintf("%.1f", ticks))
    abline(h = ticks, col = "#EAE4E1", lwd = .8)
    if (!error_bars) {
        for (i in rev(seq_along(labels))) {
            x <- d[d$model == labels[i], ]
            xx <- as.numeric(as.Date(x$midpoint))
            polygon(c(xx, rev(xx)), c(x$low, rev(x$high)), col = adjustcolor(cols[i], alpha.f = .15), border = NA)
        }
    }
    abline(h = 0, col = "#716969", lty = 2)
    abline(v = as.numeric(c(election, ban)), col = "#767071", lty = 3, lwd = 1.2)
    txt_y <- lim[2] - .02 * diff(lim)
    text(election - 4, txt_y, "Election\nNov 8", adj = c(1, 1), col = muted, cex = .72)
    text(ban + 4, txt_y, "Travel ban\nJan 27", adj = c(0, 1), col = muted, cex = .72)
    for (i in rev(seq_along(labels))) {
        x <- d[d$model == labels[i], ]
        xx <- as.Date(x$midpoint) + offsets[i]
        if (error_bars) {
            interval_col <- adjustcolor(cols[i], alpha.f = .68)
            bottom <- ifelse(x$low < lim[1], lim[1] + .006, x$low)
            top <- ifelse(x$high > lim[2], lim[2] - .006, x$high)
            segments(xx, bottom, xx, top, col = interval_col, lwd = .9)
            for (end in c("low", "high")) {
                visible <- x[[end]] >= lim[1] & x[[end]] <= lim[2]
                segments(xx[visible] - 1.15, x[[end]][visible], xx[visible] + 1.15, x[[end]][visible],
                         col = interval_col, lwd = .9)
            }
        }
        lines(xx, x$estimate, type = "o", lwd = 1.75, pch = symbols[i], cex = .67, col = cols[i])
        # Mark confidence intervals that extend beyond the fixed slide 12 scale.
        above <- x$high > lim[2]
        below <- x$low < lim[1]
        if (error_bars && any(above)) arrows(xx[above], lim[2] - .027, xx[above], lim[2] - .006,
                               length = .065, col = cols[i], lwd = 1.2)
        if (error_bars && any(below)) arrows(xx[below], lim[1] + .027, xx[below], lim[1] + .006,
                               length = .065, col = cols[i], lwd = 1.2)
    }
    legend_labels <- if (split) labels else sub(" Trump vote share$", "", labels)
    if (error_bars) {
        legend("top", inset = c(0, -.105), legend = legend_labels, col = cols, lwd = 1.75,
               pch = symbols, horiz = TRUE, bty = "n", cex = .85, text.col = muted, xpd = NA)
    } else {
        legend("bottomleft", legend = labels, col = cols, lwd = 1.75,
               pch = symbols, bty = "n", cex = .85, text.col = muted)
    }
    if (!standalone) return(invisible(NULL))
    title_text <- if (split) "Changes in the positioning gap by county political environment" else
        "Changes in the positioning gap at 25%, 50%, and 75% Trump vote share"
    test_text <- if (split) {
        paste0("Joint pre-trends: Trump-majority p ", pretty_p(tests$pre_joint_p[1]),
               "  |  Other counties p ", pretty_p(tests$pre_joint_p[2]))
    } else paste("Joint pre-trends for the vote-share interaction p", pretty_p(tests$pre_joint_p[3]))
    mtext(title_text, side = 3, line = 4, adj = 0, cex = 1.18, font = 2, col = maroon)
    mtext(test_text, side = 3, line = 2.5, adj = 0, cex = .84, col = muted)
    mtext("July 9, 2016 to March 9, 2017. Baseline is the average of three pre-election blocks.",
          side = 1, line = 4.24, adj = 0, cex = .78, col = muted)
    detail <- if (clipped) {
        "Pointwise 95% county-clustered intervals. Arrows mark intervals extending beyond the shared scale."
    } else {
        "Final 1,741 restaurants with equal total weights, restaurant and block fixed effects, and log review count. Pointwise 95% county-clustered intervals."
    }
    mtext(detail,
          side = 1, line = 5.25, adj = 0, cex = .78, col = muted)
}

dir.create(file.path(folder, "slide_panels"), showWarnings = FALSE)
for (figure in c("political_environment", "continuous_vote_share")) {
    split <- figure == "political_environment"
    file <- paste0(figure, "_error_bars.png")
    draw_pretrends(file.path(folder, file), split)
    draw_pretrends(file.path(folder, "slide_panels", file), split, standalone = FALSE)
}
draw_pretrends(file.path(folder, "slide_panels", "continuous_vote_share_slide13.png"),
               split = FALSE, standalone = FALSE, error_bars = FALSE)
print(tests, row.names = FALSE)
print(post, row.names = FALSE)
