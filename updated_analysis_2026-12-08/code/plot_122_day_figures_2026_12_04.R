# Observed means and adjusted contrasts across two 122-day election windows.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) %in% c(1, 2, 3),
          length(args) < 3 || args[[3]] %in% c("--continuous", "--two-group", "--two-group-no-fe",
                                               "--event-study", "--pre-event-share-profiles"))
folder <- args[[1]]
groups <- c("ME", "WPME", "MED")
palette <- c("#7A0019", "#B58E3D", "#898885")
muted <- "#5F5B58"
dark <- "#252321"
count_format <- function(x) format(x, big.mark = ",", trim = TRUE, scientific = FALSE)
p_label <- function(p) ifelse(p < .001, "p < .001", paste0("p = ", sub("^0", "", sprintf("%.3f", p))))
effect_label <- function(estimate) {
    label <- ifelse(abs(estimate) < .0005 & estimate != 0,
                    sprintf("%+.4f", estimate), sprintf("%+.3f", estimate))
    sub("^-", "\u2212", label)
}

clustered_mean <- function(values, county) {
    n <- length(values)
    estimate <- mean(values)
    summed <- rowsum(values - estimate, county, reorder = FALSE)
    g <- nrow(summed)
    stopifnot(g >= 2)
    se <- sqrt(g / (g - 1) * sum(summed^2)) / n
    critical <- qt(.975, g - 1)
    data.frame(estimate, se, low = estimate - critical * se, high = estimate + critical * se,
               p = 2 * pt(-abs(estimate / se), g - 1), restaurants = n, counties = g)
}

summarize <- function(data, outcome, restaurant_clusters = FALSE) {
    results <- lapply(groups, function(group) {
        d <- data[data$group == group, ]
        unit <- if (restaurant_clusters) seq_len(nrow(d)) else d$county
        periods <- rbind(clustered_mean(d$mean_pre, unit), clustered_mean(d$mean_post, unit),
                         clustered_mean(d$mean_post - d$mean_pre, unit))
        cbind(outcome, group, period = c("Pre-stigma", "Post-stigma", "Post minus pre"), periods,
              reviews_pre = sum(d$reviews_pre), reviews_post = sum(d$reviews_post))
    })
    do.call(rbind, results)
}

county_cluster_variance <- function(x, residuals, county) {
    bread <- chol2inv(chol(crossprod(x)))
    scores <- rowsum(x * residuals, county, reorder = FALSE)
    g <- nrow(scores)
    bread %*% crossprod(scores) %*% bread * g / (g - 1)
}

county_change_fit <- function(x, y, fips) {
    county <- match(fips, unique(fips))
    counts <- tabulate(county)
    n <- length(county)
    g <- length(counts)
    x_within <- x - (rowsum(x, county, reorder = FALSE) / counts)[county, , drop = FALSE]
    y_within <- y - (drop(rowsum(y, county, reorder = FALSE)) / counts)[county]
    beta <- qr.solve(x_within, y_within)
    u <- y_within - drop(x_within %*% beta)

    # Cross-check the absorbed coefficients against an explicit county-dummy regression.
    reference <- coef(lm(y ~ x + factor(county)))[1 + seq_len(ncol(x))]
    stopifnot(isTRUE(all.equal(unname(beta), unname(reference), tolerance = 1e-10)))

    cluster_variance <- county_cluster_variance(x_within, u, county)
    v <- cluster_variance * (n - 1) / (n - g - ncol(x))
    list(beta = beta, variance = v, cluster_variance = cluster_variance, counties = g, county = county,
         x_within = x_within, y_within = y_within)
}

linear_tests <- function(fit, contrast_matrix, comparison) {
    estimate <- drop(contrast_matrix %*% fit$beta)
    se <- sqrt(rowSums((contrast_matrix %*% fit$variance) * contrast_matrix))
    df <- fit$counties - 1
    critical <- qt(.975, df)
    data.frame(comparison, estimate, se, low = estimate - critical * se,
               high = estimate + critical * se, p = 2 * pt(-abs(estimate / se), df))
}

plot_rating_gap <- function(fit, vote10, interaction, file, standalone = TRUE) {
    vote_share <- 40 + 10 * vote10
    shares <- seq(max(5, min(vote_share)), min(75, max(vote_share)), length.out = 200)
    contrasts <- cbind(0, 1, 0, 0, (shares - 40) / 10)
    gap <- linear_tests(fit, contrasts, shares)

    png(file, width = 7, height = if (standalone) 5.25 else 7 * 361 / 537,
        units = "in", res = 260, bg = "white", type = "cairo")
    on.exit(dev.off())
    margins <- if (standalone) c(7.5, 5, 3.2, 1) else c(4, 4.6, .6, .9)
    par(mar = margins, family = "sans", las = 1, bty = "l", tcl = -.22,
        col.axis = dark, col.lab = dark, fg = dark, cex.lab = .9, mgp = c(2.6, .62, 0))
    plot(shares, gap$estimate, type = "n", ylim = range(-.30, .36, gap$low, gap$high), yaxt = "n",
         xlab = "2016 county Trump vote share (%)", ylab = "Change in WPME\u2013ME rating gap (stars)")
    axis(2, at = seq(-.3, .3, .1), labels = sprintf("%.1f", seq(-.3, .3, .1)))
    polygon(c(shares, rev(shares)), c(gap$low, rev(gap$high)), col = "#DFE6F0", border = NA)
    abline(h = 0, col = "#757575", lwd = .85)
    lines(shares, gap$estimate, col = "#24589D", lwd = 2.2)
    if (!standalone) return(invisible(NULL))
    mtext("Change in overall ratings", side = 3, line = 1, adj = 0, font = 2, cex = 1.5, col = "#7A0019")
    mtext(sprintf("%+.3f stars per 10 percentage points of Trump vote share (%s)",
                  interaction$estimate, p_label(interaction$p)),
          side = 1, line = 4.3, adj = 0, font = 2, cex = .9, col = "#7A0019")
    mtext(sprintf("95%% CI [%+.3f, %+.3f] for the interaction.", interaction$low, interaction$high),
          side = 1, line = 5.4, adj = 0, cex = .78, col = muted)
    mtext("Shading shows pointwise 95% county-clustered confidence intervals.",
          side = 1, line = 6.45, adj = 0, cex = .78, col = muted)
}

plot_weekly_ratings <- function(d, sample, file, standalone = TRUE) {
    d$midpoint <- as.Date(d$midpoint)
    events <- as.Date(c("2016-11-08", "2017-01-27"))
    colors <- c(ME = "#7A0019", WPME = "#9B7016")
    limits <- as.Date(c("2016-07-09", "2017-03-09"))
    y_limits <- range(d$mean_rating) + c(-.045, .085)
    groups <- names(colors)
    counts <- table(factor(sample$group, levels = groups))

    png(file, width = if (standalone) 9.8 else 7.9, height = if (standalone) 5.6 else 5.33,
        units = "in", res = 240, bg = "white", type = "cairo", pointsize = if (standalone) 12 else 14)
    on.exit(dev.off())
    margins <- if (standalone) c(5.8, 4.5, 4.5, 1.4) else c(3.5, 3.7, .6, .65)
    par(mar = margins, family = "sans", las = 1, bty = "l", tcl = -.24,
        col.axis = dark, col.lab = dark, fg = dark, mgp = c(2.6, .6, 0))
    plot(d$midpoint, d$mean_rating, type = "n", xlim = limits, ylim = y_limits, xaxt = "n",
         xlab = "Week midpoint", ylab = "Mean Google rating (stars)")
    month <- seq(as.Date("2016-08-01"), as.Date("2017-03-01"), by = "month")
    axis.Date(1, at = month, format = if (standalone) "%b %Y" else "%b")
    abline(h = axTicks(2), col = "#E8E4E1")
    abline(v = as.numeric(events), col = "#655674", lty = 3, lwd = 1.5)
    event_labels <- if (standalone) c("Election, Nov 8", "Travel ban, Jan 27") else
        c("Election\nNov 8", "Travel ban\nJan 27")
    text(events, rep(y_limits[2] - .036, 2), labels = event_labels,
         pos = 4, offset = .29, cex = .78, col = "#584866")
    for (group in groups) {
        series <- d[d$group == group, ]
        series <- series[order(series$midpoint), ]
        solid <- group == "ME"
        lines(series$midpoint, series$mean_rating, type = "o", lty = if (solid) 1 else 2,
              pch = if (solid) 16 else 15, cex = .66, lwd = 1.9, col = colors[group])
    }
    legend("topleft", legend = groups, col = colors, lty = c(1, 2), pch = c(16, 15),
           pt.cex = .7, lwd = 1.9, cex = .88, horiz = TRUE, bty = "n", inset = c(.008, .013))
    if (!standalone) return(invisible(NULL))
    mtext("Weekly ratings around the 2016 election and travel ban", side = 3, line = 2.63,
          adj = 0, font = 2, cex = 1.36, col = colors["ME"])
    mtext(sprintf("Final five-dish sample (%s ME and %s WPME restaurants)",
                  count_format(counts["ME"]), count_format(counts["WPME"])),
          side = 3, line = 1.02, adj = 0, cex = .88, col = muted)
    mtext("Observed means give equal weight to each restaurant reviewed in the week.",
          side = 1, line = 3.72, adj = 0, cex = .77, col = muted)
    mtext("Bins stay within event periods. July 9\u201311 and Nov 8\u201310 are three-day bins.",
          side = 1, line = 4.74, adj = 0, cex = .77, col = muted)
}

adjusted_contrasts <- function(d, outcome) {
    d$group <- factor(d$group, levels = groups)
    d$log_count_change <- log(d$reviews_post) - log(d$reviews_pre)
    y <- d$mean_post - d$mean_pre
    x <- model.matrix(~ group + log_count_change, d)[, -1, drop = FALSE]
    fit <- county_change_fit(x, y, d$county)
    contrast_matrix <- rbind(c(1, 0, 0), c(0, 1, 0), c(1, -1, 0))
    comparison <- c("WPME - ME", "MED - ME", "WPME - MED")
    cbind(outcome, linear_tests(fit, contrast_matrix, comparison), restaurants = nrow(d), counties = fit$counties)
}

draw_observed <- function(estimates, y_label, y_max, digits, heading = "A. Observed restaurant means",
                          legend_offset = .31, brackets = NULL) {
    pre <- estimates[estimates$period == "Pre-stigma", ]
    post <- estimates[estimates$period == "Post-stigma", ]
    changes <- estimates[estimates$period == "Post minus pre", ]
    stopifnot(identical(pre$group, groups), identical(post$group, groups),
              all(pre$restaurants == post$restaurants))
    heights <- rbind(pre$estimate, post$estimate)
    low <- rbind(pre$low, post$low)
    high <- rbind(pre$high, post$high)
    centers <- barplot(heights, beside = TRUE, width = .84, space = c(.26, 1.1), plot = FALSE)
    width <- .39
    ceiling <- if (is.na(y_max)) max(high) * 1.20 else y_max
    par(mar = if (is.null(brackets)) c(6.35, 4.9, 2.8, 1.4) else c(6.05, 5.25, .5, .5))
    plot(NA, xlim = c(min(centers) - .7, max(centers) + .7), ylim = c(0, ceiling),
         xaxt = "n", xlab = "", ylab = y_label)
    abline(h = axTicks(2), col = "#EBE8E5")
    for (i in seq_along(groups)) {
        x <- centers[, i]
        color <- palette[i]
        rect(x[1] - width, 0, x[1] + width, heights[1, i], col = adjustcolor(color, .09), border = color)
        rect(x[1] - width, 0, x[1] + width, heights[1, i], col = color, border = NA,
             density = 15, angle = 45, lwd = .75)
        rect(x[2] - width, 0, x[2] + width, heights[2, i], col = color, border = color)
        arrows(x, low[, i], x, high[, i], length = .055, angle = 90, code = 3, col = dark, lwd = 1.25)
        text(x, high[, i] + ceiling * .038, formatC(heights[, i], digits = digits, format = "f"),
             col = dark, cex = .95, font = 2)
    }
    group_x <- colMeans(centers)
    mtext(groups, side = 1, at = group_x, line = .54, font = 2, cex = .93)
    mtext(paste0("N = ", count_format(pre$restaurants)), side = 1, at = group_x, line = 1.46, cex = .82)
    mtext(paste0(effect_label(changes$estimate), " (", p_label(changes$p), ")"),
          side = 1, at = group_x, line = 2.41, cex = .79)
    legend(mean(range(centers)), -ceiling * legend_offset, bty = "n", xpd = NA, xjust = .5, yjust = 1,
           legend = c("Pre-stigma", "Post-stigma"),
           fill = rep("#747170", 2), border = rep("#747170", 2), density = c(15, NA),
           angle = c(45, 0), horiz = TRUE, cex = .82)
    if (is.null(brackets)) {
        mtext(heading, side = 3, line = 1.65, adj = 0, font = 2, cex = 1.15, col = dark)
        mtext("Paired changes and p values appear below each group.", side = 3, line = .38, adj = 0, cex = .87, col = muted)
    } else {
        y <- ceiling * .865
        for (i in 1:2) {
            from <- group_x[i] + .14
            to <- group_x[i + 1] - .14
            lines(c(from, from, to, to), y + ceiling * c(-.027, 0, 0, -.027), lwd = 1.15, col = dark)
            label <- paste(paste(brackets$period[brackets$pair == i], p_label(brackets$p[brackets$pair == i])),
                           collapse = "\n")
            text(mean(c(from, to)), y + ceiling * .061, label, cex = 1.00, col = dark)
        }
    }
}

authenticity_level_tests <- function(d, restaurant_clusters = FALSE) {
    pairs <- list(c("ME", "WPME"), c("WPME", "MED"))
    do.call(rbind, lapply(seq_along(pairs), function(i) {
        pair <- pairs[[i]]
        sub <- d[d$group %in% pair, ]
        first <- sub$group == pair[1]
        n <- sum(first)
        m <- sum(!first)
        unit <- if (restaurant_clusters) seq_len(nrow(sub)) else sub$county
        do.call(rbind, lapply(c("Pre", "Post"), function(period) {
            y <- sub[[paste0("mean_", tolower(period))]]
            a <- mean(y[first])
            b <- mean(y[!first])
            contribution <- ifelse(first, (y - a) / n, -(y - b) / m)
            score <- rowsum(contribution, unit, reorder = FALSE)
            g <- nrow(score)
            se <- sqrt(sum(score^2) * g / (g - 1) * (n + m - 1) / (n + m - 2))
            critical <- qt(.975, g - 1)
            data.frame(pair = i, comparison = paste(pair, collapse = " - "), period,
                       estimate = a - b, se, low = a - b - critical * se, high = a - b + critical * se,
                       p = 2 * pt(-abs((a - b) / se), g - 1), first_n = n, second_n = m, counties = g)
        }))
    }))
}

draw_adjusted <- function(results, x_label, span = max(abs(c(results$low, results$high))),
                          heading = "B. Adjusted differences in change") {
    par(mar = c(6.35, 7.0, 2.8, 1.6))
    y <- 3:1
    limits <- c(-1, 1) * span * 1.22
    plot(NA, xlim = limits, ylim = c(.45, 3.65), yaxt = "n", xlab = "", ylab = "")
    axis(2, at = y, labels = gsub(" - ", " \u2212 ", results$comparison), tick = FALSE, line = .12, cex.axis = .93)
    abline(v = axTicks(1), col = "#EBE8E5")
    abline(v = 0, lty = 2, col = "#898885")
    colors <- c(palette[2], palette[3], palette[2])
    arrows(results$low, y, results$high, y, length = .066, angle = 90, code = 3, col = colors, lwd = 1.45)
    points(results$estimate, y, pch = 19, col = colors, cex = 1.17)
    text(results$estimate, y + .25, paste0(effect_label(results$estimate), " (", p_label(results$p), ")"),
         cex = .89, col = dark)
    title(xlab = x_label, line = 2.15)
    mtext(heading, side = 3, line = 1.65, adj = 0, font = 2, cex = 1.15, col = dark)
    mtext("Positive values mean a larger increase for the first group.",
          side = 3, line = .38, adj = 0, cex = .87, col = muted)
}

figure_notes <- function(title_text, count_label, split = FALSE) {
    mtext(title_text, side = 3, line = 2.45, at = .042, adj = 0, outer = TRUE, font = 2, cex = 1.5, col = palette[1])
    mtext("Pre-stigma: Jul 9-Nov 7, 2016. Post-stigma: Nov 8, 2016-Mar 9, 2017. Both periods are 122 days.",
          side = 3, line = .93, at = .042, adj = 0, outer = TRUE, cex = .87, col = muted)
    mtext("Equal restaurant weights and 95% county-clustered confidence intervals in both panels.",
          side = 1, line = .15, at = .042, adj = 0, outer = TRUE, cex = .76, col = muted)
    mtext(paste0("Panel B regresses restaurant-level changes on positioning and changes in log ", count_label,
                 ", with county fixed effects."),
          side = 1, line = 1.04, at = .042, adj = 0, outer = TRUE, cex = .76, col = muted)
    mtext("MED is Mediterranean-first with no review mention of any of the six screened dishes.",
          side = 1, line = 1.92, at = .042, adj = 0, outer = TRUE, cex = .76, col = muted)
    if (split) {
        mtext("County Trump vote share uses all votes cast for president in 2016. Majority exceeds 50%. Minority is 50% or less.",
              side = 1, line = 2.8, at = .042, adj = 0, outer = TRUE, cex = .76, col = muted)
    }
}

plot_outcome <- function(estimates, contrasts, file, title_text, y_label, y_max, x_label, count_label, digits) {
    png(file.path(folder, file), width = 13.9, height = 6.05, units = "in", res = 240, bg = "white", type = "cairo")
    layout(matrix(1:2, nrow = 1), widths = c(1, 1.02))
    par(oma = c(4.0, .8, 4.7, .7), family = "sans", las = 1, bty = "l", tcl = -.25,
        col.axis = dark, col.lab = dark, fg = dark, xaxs = "i", yaxs = "i")
    draw_observed(estimates, y_label, y_max, digits)
    draw_adjusted(contrasts, x_label)
    figure_notes(title_text, count_label)
    dev.off()
}

strata <- c("Trump-majority counties", "Trump-minority counties")

county_vote_shares <- function(path) {
    election <- read.csv(path)
    election <- election[election$year == 2016 & !is.na(election$FIPS), ]
    election$FIPS[election$FIPS == 36000] <- 29095
    total <- with(election, tapply(candidatevotes, FIPS, sum, na.rm = TRUE))
    trump <- with(election[election$candidate %in% "Donald Trump", ], tapply(candidatevotes, FIPS, sum, na.rm = TRUE))
    total <- total[total > 0 & names(total) %in% names(trump)]
    trump[names(total)] / total
}

fit_rating_event_study <- function(d, vote_share, screen, display_shares = NULL) {
    d$vote10 <- (as.numeric(vote_share[as.character(d$county)]) - .4) * 10
    stopifnot(!anyNA(d$vote10), all(table(d$restaurant) > 1L))
    d$wpme <- as.integer(d$group == "WPME")
    d$wpme_vote <- d$wpme * d$vote10
    d$log_reviews <- log(d$reviews)
    d$weight <- 1 / ave(rep(1, nrow(d)), d$restaurant, FUN = length)
    stopifnot(all(abs(tapply(d$weight, d$restaurant, sum) - 1) < 1e-12))
    fit <- fixest::feols(mean_rating ~ i(block, wpme, ref = -1) + i(block, vote10, ref = -1) +
                            i(block, wpme_vote, ref = -1) + log_reviews | restaurant + block,
                        data = d, weights = ~weight, vcov = ~county,
                        ssc = fixest::ssc(K.fixef = "nonnested", t.df = "min"), notes = FALSE)
    stopifnot(nobs(fit) == nrow(d), length(fit$collin.var) == 0L)

    blocks <- unique(d[c("block", "start", "end")])
    blocks <- blocks[order(blocks$block), ]
    ref <- blocks$block == -1L
    cutoff <- as.Date(blocks$end[ref])
    blocks$days <- as.integer(as.Date(blocks$end) - as.Date(blocks$start))
    blocks$weeks <- (as.numeric(as.Date(blocks$start) - cutoff) + (blocks$days - 1) / 2) / 7
    counts <- table(d$block, d$group)
    blocks$ME <- unname(counts[as.character(blocks$block), "ME"])
    blocks$WPME <- unname(counts[as.character(blocks$block), "WPME"])
    terms <- paste0("block::", blocks$block[!ref], ":wpme_vote")
    beta <- coef(fit)[terms]
    v <- vcov(fit)[terms, terms, drop = FALSE]
    stopifnot(!anyNA(beta))
    g <- length(unique(d$county))
    contrast_fit <- list(beta = beta, variance = v, counties = g)
    bands <- linear_tests(contrast_fit, diag(length(beta)), terms)
    for (field in c("estimate", "se", "low", "high", "p")) {
        blocks[[field]] <- NA_real_
        blocks[[field]][!ref] <- bands[[field]]
    }
    blocks$estimate[ref] <- 0

    pre <- blocks$block[!ref] < -1L
    v_pre <- v[pre, pre, drop = FALSE]
    pre_stat <- drop(crossprod(beta[pre], solve(v_pre, beta[pre]))) / sum(pre)
    pre_p <- pf(pre_stat, sum(pre), g - 1, lower.tail = FALSE)

    # GLS contrast for a linear change in the interaction per two weeks before the event.
    time <- (blocks$weeks[!ref][pre] - blocks$weeks[ref]) / 2
    trend <- solve(v_pre, time)
    trend <- trend / sum(trend * time)
    pre_weights <- numeric(length(beta))
    pre_weights[pre] <- trend
    pre_slope <- linear_tests(contrast_fit, matrix(pre_weights, nrow = 1), "Linear pre-trend")

    post_weights <- ifelse(blocks$block[!ref] >= 0L, blocks$days[!ref], 0)
    avg_post <- linear_tests(contrast_fit, matrix(post_weights / sum(post_weights), nrow = 1),
                             "Average post-event change")
    new <- d[!duplicated(d$restaurant), ]
    event <- unique(d$event)
    profiles <- NULL
    if (length(display_shares)) {
        w_terms <- paste0("block::", blocks$block[!ref], ":wpme")
        profile_terms <- c(w_terms, terms)
        profile_fit <- list(beta = coef(fit)[profile_terms],
                            variance = vcov(fit)[profile_terms, profile_terms, drop = FALSE], counties = g)
        id <- diag(length(terms))
        profiles <- do.call(rbind, lapply(display_shares, function(share) {
            # The WPME main term and interaction give the fitted gap at a given vote share.
            x <- (share - 40) / 10
            prediction <- linear_tests(profile_fit, cbind(id, x * id), w_terms)
            line <- blocks[, c("block", "start", "end", "weeks", "ME", "WPME")]
            for (field in c("estimate", "se", "low", "high", "p")) {
                line[[field]] <- if (field == "p") NA_real_ else 0
                line[[field]][!ref] <- prediction[[field]]
            }
            stopifnot(isTRUE(all.equal(line$estimate[!ref], unname(coef(fit)[w_terms] + x * beta))))
            cbind(event, screen, vote_share = share, line)
        }))
    }
    list(blocks = cbind(event, screen, blocks), profiles = profiles,
         tests = data.frame(event, screen, ME = sum(new$group == "ME"), WPME = sum(new$group == "WPME"),
                            counties = g, reviews = sum(d$reviews), pre_joint_p = pre_p, pre_leads = sum(pre),
                            pre_slope = pre_slope$estimate, pre_low = pre_slope$low, pre_high = pre_slope$high,
                            average_post = avg_post$estimate, post_low = avg_post$low, post_high = avg_post$high,
                            post_p = avg_post$p))
}

draw_rating_event_study <- function(d, limits, compact = FALSE) {
    ref <- d$block == -1L
    color <- ifelse(d$block < 0, "#596773", "#286092")
    label <- if (compact) "Stars per 10 pp" else "Change in WPME\u2013ME slope (stars per 10 pp)"
    plot(d$weeks, d$estimate, type = "n", ylim = limits, xlab = "Weeks relative to event",
         ylab = label)
    abline(h = axTicks(2), col = "#ECE8E5")
    abline(h = 0, lty = 2, col = "#86817D")
    abline(v = 0, lty = 3, col = "#655674", lwd = 1.4)
    arrows(d$weeks[!ref], d$low[!ref], d$weeks[!ref], d$high[!ref],
           angle = 90, code = 3, length = .035, col = color[!ref])
    points(d$weeks[!ref], d$estimate[!ref], pch = 16, cex = .83, col = color[!ref])
    points(d$weeks[ref], 0, pch = 23, bg = "white", col = color[ref], cex = .99)
}

plot_pre_event_share_profiles <- function(profiles, event, limits, file) {
    d <- profiles[profiles$event == event, ]
    shares <- unique(d$vote_share)
    colors <- c("#7A2038", "#96701E", "#4F555A")
    symbols <- c(16, 17, 15)
    offsets <- c(.18, 0, -.18)
    ticks <- seq(ceiling(limits[1] * 2) / 2, floor(limits[2] * 2) / 2, by = .5)
    png(file, width = 8.6, height = 4.62, units = "in", res = 240, bg = "white", type = "cairo",
        pointsize = 13)
    on.exit(dev.off())
    par(family = "sans", las = 1, bty = "l", tcl = -.24, mgp = c(2.65, .6, 0),
        mar = c(3.6, 5.25, 1.9, .9), col.axis = muted, col.lab = muted, fg = muted)
    plot(d$weeks, d$estimate, type = "n", ylim = limits, yaxt = "n", yaxs = "i",
         xlab = "Weeks relative to event", ylab = "")
    mtext("Change in WPME\u2212ME rating gap (stars)", side = 2, line = 3.15, las = 0, cex = .85, col = muted)
    axis(2, at = ticks)
    abline(h = ticks, col = "#EAE4E1")
    abline(h = 0, lty = 2, col = "#86817D")
    abline(v = 0, lty = 3, col = "#655674", lwd = 1.2)
    for (i in rev(seq_along(shares))) {
        series <- d[d$vote_share == shares[i], ]
        estimated <- series$block != -1
        x <- series$weeks + offsets[i] * estimated
        arrows(x[estimated], series$low[estimated], x[estimated], series$high[estimated],
               angle = 90, code = 3, length = .038, lwd = .85,
               col = adjustcolor(colors[i], alpha.f = .65))
        lines(x, series$estimate, col = colors[i], lwd = 1.6)
        points(x[estimated], series$estimate[estimated], col = colors[i], pch = symbols[i], cex = .62)
    }
    ref <- unique(d$weeks[d$block == -1])
    points(ref, 0, pch = 23, bg = "white", cex = .9)
    legend("top", inset = c(0, -.105), legend = paste0(shares, "%"),
           col = colors, pch = symbols, lwd = 1.6, horiz = TRUE, bty = "n", cex = .83, xpd = NA)
}

plot_rating_event_studies <- function(fits, title, file) {
    limits <- range(0, unlist(lapply(fits, function(fit) c(fit$blocks$low, fit$blocks$high))), na.rm = TRUE)
    limits <- limits + c(-.025, .06) * diff(limits)
    png(file, width = 12, height = 5.7, units = "in", res = 240, bg = "white", type = "cairo")
    on.exit(dev.off())
    par(mfrow = c(1, 2), mar = c(4.25, 5.25, 3.8, 1.35), oma = c(3.65, 0, 3.1, .6),
        family = "sans", las = 1, bty = "l", tcl = -.24, mgp = c(2.8, .65, 0),
        col.axis = dark, col.lab = dark, fg = dark)
    for (fit in fits) {
        d <- fit$blocks
        test <- fit$tests
        draw_rating_event_study(d, limits)
        mtext(test$event, side = 3, line = 2.35, adj = 0, font = 2, cex = 1.08, col = "#7A0019")
        mtext(sprintf("Joint pre-trends %s  |  %s ME, %s WPME",
                      p_label(test$pre_joint_p), count_format(test$ME), count_format(test$WPME)),
              side = 3, line = .96, adj = 0, cex = .79, col = muted)
    }
    mtext(title, side = 3, outer = TRUE, at = .07, line = .82, adj = 0, cex = 1.3, font = 2, col = "#7A0019")
    mtext("The diamond marks the last 14 days before each event. Bars show pointwise 95% county-clustered intervals.",
          side = 1, outer = TRUE, at = .07, line = .78, adj = 0, cex = .76, col = muted)
    mtext("Election follow-up ends before the ban. The ban panel starts on Election Day. Short edge blocks stay within their event periods.",
          side = 1, outer = TRUE, at = .07, line = 2, adj = 0, cex = .76, col = muted)
}

render_pretrend_slide_assets <- function(folder, sample) {
    output <- file.path(folder, "slide_panels")
    dir.create(output, showWarnings = FALSE)
    weekly <- read.csv(file.path(folder, "weekly_rating_means.csv"))
    plot_weekly_ratings(weekly, sample, file.path(output, "observed_weekly_ratings.png"), standalone = FALSE)
    coefficients <- read.csv(file.path(folder, "event_study_coefficients.csv"))
    for (screen in c("Any review year", "Before event")) {
        data <- coefficients[coefficients$screen == screen, ]
        limits <- range(0, data$low, data$high, na.rm = TRUE)
        limits <- limits + c(-.06, .08) * diff(limits)
        for (event in c("Election", "Travel ban")) {
            name <- paste(if (screen == "Any review year") "final" else "pre_event",
                          if (event == "Election") "election.png" else "ban.png", sep = "_")
            height <- if (screen == "Any review year") 2.52 else 4
            png(file.path(output, name), width = 7.45, height = height, units = "in", res = 240,
                bg = "white", type = "cairo", pointsize = 13)
            par(mar = c(3.3, 3.6, .55, .7), family = "sans", las = 1, bty = "l", tcl = -.21,
                col.axis = dark, col.lab = dark, fg = dark, mgp = c(2.3, .55, 0))
            draw_rating_event_study(data[data$event == event, ], limits, compact = TRUE)
            dev.off()
        }
    }
}

fit_vote_split <- function(data, outcome, vote_share) {
    county_share <- unname(vote_share[as.character(data$county)])
    available <- !is.na(county_share)
    unlinked <- sum(!available)
    data <- data[available, ]
    county_share <- county_share[available]
    stopifnot(all(county_share >= 0 & county_share <= 1))
    group <- ifelse(county_share > .5, strata[1], strata[2])
    parts <- lapply(strata, function(stratum) {
        d <- data[group == stratum, ]
        list(means = cbind(stratum, summarize(d, outcome)),
             contrasts = cbind(stratum, adjusted_contrasts(d, outcome)))
    })
    a <- parts[[1]]$contrasts
    b <- parts[[2]]$contrasts
    stopifnot(identical(a$comparison, b$comparison), a$restaurants[1] + b$restaurants[1] == nrow(data))
    # The county clusters are disjoint across strata.
    estimate <- a$estimate - b$estimate
    v_a <- a$se^2
    v_b <- b$se^2
    se <- sqrt(v_a + v_b)
    df <- (v_a + v_b)^2 / (v_a^2 / (a$counties - 1) + v_b^2 / (b$counties - 1))
    critical <- qt(.975, df)
    difference <- data.frame(outcome, comparison = a$comparison, estimate, se,
                             low = estimate - critical * se, high = estimate + critical * se,
                             p = 2 * pt(-abs(estimate / se), df))
    list(means = do.call(rbind, lapply(parts, `[[`, "means")),
         contrasts = do.call(rbind, lapply(parts, `[[`, "contrasts")),
         difference = difference, unlinked = unlinked)
}

plot_vote_split <- function(fit, file, title_text, y_label, y_max, x_label, count_label, digits) {
    png(file.path(folder, file), width = 13.9, height = 10.55, units = "in", res = 230,
        bg = "white", type = "cairo")
    layout(matrix(1:4, ncol = 2, byrow = TRUE), widths = c(1, 1.02))
    par(oma = c(5.05, .8, 4.7, .7), family = "sans", las = 1, bty = "l", tcl = -.25,
        col.axis = dark, col.lab = dark, fg = dark, xaxs = "i", yaxs = "i")
    ceiling <- if (is.na(y_max)) max(fit$means$high[fit$means$period != "Post minus pre"]) * 1.20 else y_max
    span <- max(abs(c(fit$contrasts$low, fit$contrasts$high)))
    for (stratum in strata) {
        means <- fit$means[fit$means$stratum == stratum, ]
        contrasts <- fit$contrasts[fit$contrasts$stratum == stratum, ]
        draw_observed(means, y_label, ceiling, digits, heading = paste0("A. Observed means | ", stratum),
                      legend_offset = .245)
        draw_adjusted(contrasts, x_label, span)
    }
    figure_notes(title_text, count_label, split = TRUE)
    if (fit$unlinked > 0L) {
        mtext(paste0("Restaurants omitted due to missing county vote share: ", fit$unlinked, "."),
              side = 1, line = 3.65, at = .042, adj = 0, outer = TRUE, cex = .76, col = muted)
    }
    dev.off()
}

fit_continuous_vote <- function(d, outcome, vote_share, draws = 4000L) {
    d$share <- unname(vote_share[as.character(d$county)])
    unlinked <- sum(is.na(d$share))
    d <- d[!is.na(d$share), ]
    stopifnot(all(d$share >= 0 & d$share <= 1))
    vote10 <- (d$share - .4) * 10
    wpme <- as.integer(d$group == "WPME")
    med <- as.integer(d$group == "MED")
    x <- cbind(wpme, med, wpme_vote = wpme * vote10, med_vote = med * vote10,
               log_count_change = log(d$reviews_post) - log(d$reviews_pre))
    y <- d$mean_post - d$mean_pre
    fit <- county_change_fit(x, y, d$county)
    contrasts <- rbind(c(0, 0, 1, 0, 0), c(0, 0, 0, 1, 0), c(0, 0, 1, -1, 0))
    tests <- linear_tests(fit, contrasts, c("WPME - ME", "MED - ME", "WPME - MED"))
    joint <- fit$beta[3:4]
    f <- drop(crossprod(joint, solve(fit$variance[3:4, 3:4], joint))) / 2
    joint_p <- pf(f, 2, fit$counties - 1, lower.tail = FALSE)

    bands <- cut(d$share, c(-Inf, .2, .3, .4, .5, .6, Inf), right = FALSE, labels = FALSE)
    band_levels <- sort(unique(bands))
    anchors <- vapply(band_levels, function(k) mean(d$share[bands == k]), numeric(1))
    key <- expand.grid(band = band_levels, group = groups, stringsAsFactors = FALSE)
    key$vote_share <- anchors[match(key$band, band_levels)]
    support <- table(factor(d$group, levels = groups), factor(bands, levels = band_levels))
    stopifnot(all(support > 0))
    z <- (key$vote_share - .4) * 10
    scenario <- cbind(key$group == "WPME", key$group == "MED",
                      (key$group == "WPME") * z, (key$group == "MED") * z,
                      rep(mean(x[, "log_count_change"]), nrow(key)))

    clusters <- split(seq_len(nrow(d)), fit$county)
    county_band <- vapply(clusters, function(index) {
        b <- unique(bands[index])
        stopifnot(length(b) == 1)
        b
    }, integer(1))
    cluster_blocks <- split(seq_along(clusters), county_band)
    k <- ncol(x)
    raw_end <- 2 + k
    sufficient <- do.call(rbind, lapply(clusters, function(index) {
        xx <- fit$x_within[index, , drop = FALSE]
        yy <- fit$y_within[index]
        c(length(index), sum(y[index]), colSums(x[index, , drop = FALSE]),
          as.vector(crossprod(xx)), drop(crossprod(xx, yy)))
    }))

    # The groups use the same observed county mix at each vote-share anchor.
    predict_change <- function(beta, weights) {
        totals <- rowsum(sufficient[, seq_len(raw_end), drop = FALSE] * weights, county_band)
        totals <- totals[as.character(key$band), , drop = FALSE]
        baseline <- totals[, 2] / totals[, 1]
        covariates <- totals[, 2 + seq_len(k), drop = FALSE] / totals[, 1]
        baseline + drop((scenario - covariates) %*% beta)
    }
    prediction <- predict_change(fit$beta, rep(1, fit$counties))
    # Resample whole counties inside each vote-share band, carrying along all their restaurants.
    boot <- replicate(draws, {
        sampled <- unlist(lapply(cluster_blocks, function(ids) ids[sample.int(length(ids), length(ids), TRUE)]))
        weights <- tabulate(sampled, nbins = fit$counties)
        totals <- drop(weights %*% sufficient)
        gram <- matrix(totals[raw_end + seq_len(k * k)], k, k)
        xy <- totals[raw_end + k * k + seq_len(k)]
        predict_change(solve(gram, xy), weights)
    })
    limits <- t(apply(boot, 1, quantile, probs = c(.025, .975), names = FALSE))
    bands_result <- cbind(outcome, key, estimate = prediction, low = limits[, 1], high = limits[, 2],
                          observed_restaurants = as.vector(t(support)))
    gap <- split(prediction, key$group)
    stopifnot(isTRUE(all.equal(unname(gap$WPME - gap$ME), unname(fit$beta[1] + (anchors - .4) * 10 * fit$beta[3]),
                              tolerance = 1e-12)))
    list(predictions = bands_result, tests = cbind(outcome, tests, joint_p,
               restaurants = nrow(d), counties = fit$counties),
         joint_p = joint_p, counties = fit$counties, unlinked = unlinked,
         counts = table(factor(d$group, levels = groups)))
}

plot_continuous_vote <- function(fit, file, title_text, y_label, count_label) {
    data <- fit$predictions
    png(file.path(folder, file), width = 10.8, height = 6.3, units = "in", res = 240,
        bg = "white", type = "cairo")
    par(mar = c(6.9, 6.4, 6.4, 1.65), family = "sans", las = 1, bty = "l",
        tcl = -.25, col.axis = dark, col.lab = dark, fg = dark, xaxs = "i", yaxs = "i")
    limits <- extendrange(c(0, data$low, data$high), f = .09)
    plot(NA, xlim = extendrange(100 * data$vote_share, f = .04), ylim = limits,
         xaxt = "n", xlab = "", ylab = y_label)
    ticks <- pretty(100 * data$vote_share, n = 7)
    axis(1, at = ticks, labels = paste0(ticks, "%"))
    title(xlab = "2016 county Trump vote share", line = 2.1)
    abline(h = axTicks(2), col = "#EBE8E5")
    abline(h = 0, col = "#777471", lty = 2)
    styles <- c(1, 2, 3)
    for (i in seq_along(groups)) {
        rows <- data[data$group == groups[i], ]
        x <- 100 * rows$vote_share
        polygon(c(x, rev(x)), c(rows$low, rev(rows$high)), col = adjustcolor(palette[i], .17), border = NA)
    }
    for (i in seq_along(groups)) {
        rows <- data[data$group == groups[i], ]
        lines(100 * rows$vote_share, rows$estimate, col = palette[i], lwd = 2.5, lty = styles[i])
        points(100 * rows$vote_share, rows$estimate, col = palette[i], pch = 19, cex = .64)
    }
    legend("top", legend = paste0(groups, " (N = ", count_format(fit$counts), ")"), lty = styles, lwd = 2.5,
           col = palette, bty = "n", horiz = TRUE, cex = .9, inset = c(0, .03))
    mtext(title_text, 3, 4.15, adj = 0, font = 2, cex = 1.42, col = palette[1])
    mtext("Pre-stigma: Jul 9-Nov 7, 2016. Post-stigma: Nov 8, 2016-Mar 9, 2017.",
          3, 2.85, adj = 0, cex = .83, col = muted)
    test_labels <- paste0(gsub(" - ", " \u2212 ", fit$tests$comparison), " ", p_label(fit$tests$p))
    mtext(paste0("Vote-share interactions per 10 points   ", paste(test_labels, collapse = "   |   ")),
          3, 1.55, adj = 0, cex = .79, col = dark)
    mtext(paste0("Joint interaction test ", p_label(fit$joint_p), "   |   ", fit$counties, " county clusters"),
          3, .45, adj = 0, cex = .79, col = muted)
    mtext(paste0("Equal restaurant weights. County fixed effects and change in log ", count_label, "."),
          1, 3.25, adj = 0, cex = .72, col = muted)
    mtext("The lines use the same county mix within each vote-share band and a common review-count change.",
          1, 4.14, adj = 0, cex = .72, col = muted)
    mtext("Shading shows pointwise 95% intervals from resampling counties.",
          1, 5.03, adj = 0, cex = .72, col = muted)
    if (fit$unlinked > 0L) {
        mtext(paste0("Restaurants omitted due to missing county vote share: ", fit$unlinked, "."),
              1, 5.92, adj = 0, cex = .72, col = muted)
    }
    dev.off()
}

rating_data <- read.csv(file.path(folder, "ratings_pairs.csv"))
if (length(args) == 2 && args[[2]] == "--pretrends-slide-assets") {
    render_pretrend_slide_assets(folder, rating_data)
    quit(save = "no")
}
if (length(args) == 3 && args[[3]] == "--pre-event-share-profiles") {
    if (dir.exists(".r-library")) .libPaths(c(normalizePath(".r-library"), .libPaths()))
    d <- read.csv(file.path(folder, "restaurant_event_blocks.csv"))
    votes <- county_vote_shares(args[[2]])
    events <- c("Election", "Travel ban")
    fits <- lapply(events, function(event) {
        fit_rating_event_study(d[d$event == event & d$pre_event_dish == 1L, ], votes,
                               "Before event", display_shares = c(75, 50, 25))
    })
    profiles <- do.call(rbind, lapply(fits, `[[`, "profiles"))
    verified <- subset(read.csv(file.path(folder, "event_study_tests.csv")), screen == "Before event")
    tests <- do.call(rbind, lapply(fits, `[[`, "tests"))
    stopifnot(isTRUE(all.equal(tests$pre_joint_p, verified$pre_joint_p)),
              identical(tests$ME, verified$ME), identical(tests$WPME, verified$WPME))
    write.csv(profiles, file.path(folder, "pre_event_gap_by_vote_share.csv"), row.names = FALSE)
    output <- file.path(folder, "slide_panels")
    dir.create(output, showWarnings = FALSE)
    limits <- c(min(-.3, profiles$low) - .08, max(.36, profiles$high) + .12)
    for (event in events) {
        file <- paste0("pre_event_", if (event == "Election") "election" else "ban", "_share_profiles.png")
        plot_pre_event_share_profiles(profiles, event, limits, file.path(output, file))
    }
    quit(save = "no")
}
if (length(args) == 3 && args[[3]] == "--event-study") {
    if (dir.exists(".r-library")) .libPaths(c(normalizePath(".r-library"), .libPaths()))
    d <- read.csv(file.path(folder, "restaurant_event_blocks.csv"))
    votes <- county_vote_shares(args[[2]])
    events <- c("Election", "Travel ban")
    fits <- lapply(events, function(event) {
        event_data <- d[d$event == event, ]
        pairs <- rating_data[rating_data$group %in% c("ME", "WPME"), ]
        stopifnot(length(unique(event_data$restaurant)) == nrow(pairs))
        list(any_year = fit_rating_event_study(event_data, votes, "Any review year"),
             pre_event = fit_rating_event_study(event_data[event_data$pre_event_dish == 1L, ], votes, "Before event"))
    })
    models <- unlist(fits, recursive = FALSE)
    write.csv(do.call(rbind, lapply(models, `[[`, "blocks")), file.path(folder, "event_study_coefficients.csv"), row.names = FALSE)
    write.csv(do.call(rbind, lapply(models, `[[`, "tests")), file.path(folder, "event_study_tests.csv"), row.names = FALSE)
    plot_rating_event_studies(lapply(fits, `[[`, "any_year"), "Rating-gap pre-trends in the final five-dish sample",
                              file.path(folder, "event_study_final_sample.png"))
    plot_rating_event_studies(lapply(fits, `[[`, "pre_event"), "Rating-gap pre-trends using dish evidence before each event",
                              file.path(folder, "event_study_pre_event_dish.png"))
    quit(save = "no")
}
if (length(args) == 2 && args[[2]] == "--weekly-ratings") {
    weekly <- read.csv(file.path(folder, "weekly_rating_means.csv"))
    sample <- rating_data[rating_data$group %in% c("ME", "WPME"), ]
    review_totals <- with(sample, tapply(reviews_pre + reviews_post, group, sum))
    weekly_totals <- with(weekly, tapply(reviews, group, sum))
    stopifnot(all(review_totals == weekly_totals))
    plot_weekly_ratings(weekly, sample, file.path(folder, "weekly_ratings_election_and_ban.png"))
    quit(save = "no")
}
if (length(args) == 3 && args[[3]] %in% c("--two-group", "--two-group-no-fe")) {
    d <- rating_data[rating_data$group %in% c("ME", "WPME"), ]
    share <- unname(county_vote_shares(args[[2]])[as.character(d$county)])
    d <- d[!is.na(share), ]
    wpme <- as.integer(d$group == "WPME")
    vote10 <- (share[!is.na(share)] - .4) * 10
    log_count_change <- log(d$reviews_post) - log(d$reviews_pre)
    rating_change <- d$mean_post - d$mean_pre
    terms <- c("WPME - ME at 40% Trump vote share", "WPME x Trump vote share per 10 points",
               "Change in log review count")
    if (args[[3]] == "--two-group-no-fe") {
        model <- lm(rating_change ~ wpme * vote10 + log_count_change)
        x <- model.matrix(model)
        variance <- county_cluster_variance(x, residuals(model), d$county) *
            (nrow(d) - 1) / df.residual(model)
        fit <- list(beta = coef(model), variance = variance, counties = length(unique(d$county)))
        terms <- c("Intercept", terms[1], "Trump vote share per 10 points (ME)", terms[3], terms[2])
        results <- cbind(linear_tests(fit, diag(ncol(x)), terms),
                         restaurants_ME = sum(d$group == "ME"), restaurants_WPME = sum(wpme),
                         counties = fit$counties, reviews_pre = sum(d$reviews_pre), reviews_post = sum(d$reviews_post))
        write.csv(results, file.path(folder, "122_day_two_group_rating_regression_no_county_fe.csv"), row.names = FALSE)
        interaction <- results[results$comparison == terms[5], ]
        plot_rating_gap(fit, vote10, interaction, file.path(folder, "rating_gap_change_no_county_fe.png"))
        plot_rating_gap(fit, vote10, interaction, file.path(folder, "rating_gap_change_slide.png"),
                        standalone = FALSE)
        quit(save = "no")
    }
    x <- cbind(wpme, wpme_vote = wpme * vote10, log_count_change)
    fit <- county_change_fit(x, rating_change, d$county)
    results <- lapply(list("All county fixed effects counted" = fit$variance,
                           "Same as original slide" = fit$cluster_variance,
                           "Nested county fixed effects" = fit$cluster_variance *
                               (nrow(d) - 1) / (nrow(d) - 1 - ncol(x))), function(variance) {
        fit$variance <- variance
        linear_tests(fit, diag(ncol(x)), terms)
    })
    results <- do.call(rbind, Map(function(label, result) cbind(correction = label, result),
                                  names(results), results))
    results <- cbind(results, restaurants_ME = sum(d$group == "ME"), restaurants_WPME = sum(wpme),
                     counties = fit$counties, reviews_pre = sum(d$reviews_pre), reviews_post = sum(d$reviews_post))
    write.csv(results, file.path(folder, "122_day_two_group_rating_regression.csv"), row.names = FALSE)
    quit(save = "no")
}
auth_data <- read.csv(file.path(folder, "authenticity_pairs.csv"))
if (length(args) == 2 && args[[2]] %in% c("--authenticity-brackets", "--authenticity-restaurants")) {
    restaurant_clusters <- args[[2]] == "--authenticity-restaurants"
    tests <- authenticity_level_tests(auth_data, restaurant_clusters)
    estimates <- summarize(auth_data, "Authenticity", restaurant_clusters)
    suffix <- if (restaurant_clusters) "_restaurant_clustered" else ""
    if (restaurant_clusters) {
        names(tests)[names(tests) == "counties"] <- "restaurant_clusters"
        names(estimates)[names(estimates) == "counties"] <- "restaurant_clusters"
        write.csv(estimates, file.path(folder, "authenticity_122_day_means_restaurant_clustered.csv"), row.names = FALSE)
    }
    write.csv(tests, file.path(folder, paste0("authenticity_122_day_bracket_tests", suffix, ".csv")), row.names = FALSE)
    png(file.path(folder, paste0("authenticity_122_days_with_brackets", suffix, ".png")), width = 7.5, height = 5,
        units = "in", res = 300, bg = "white", type = "cairo")
    par(family = "sans", las = 1, bty = "l", tcl = -.25, col.axis = dark, col.lab = dark,
        fg = dark, xaxs = "i", yaxs = "i")
    ceiling <- max(estimates$high[estimates$period != "Post minus pre"]) * 1.36
    draw_observed(estimates, "Mean authenticity dictionary score", ceiling, 3,
                  legend_offset = .247, brackets = tests)
    dev.off()
    quit(save = "no")
}
if (length(args) == 3) {
    votes <- county_vote_shares(args[[2]])
    set.seed(20261204)
    auth <- fit_continuous_vote(auth_data, "Authenticity", votes)
    rating <- fit_continuous_vote(rating_data, "Ratings", votes)
    write.csv(rbind(auth$predictions, rating$predictions),
              file.path(folder, "122_day_continuous_vote_adjusted_changes.csv"), row.names = FALSE)
    write.csv(rbind(auth$tests, rating$tests),
              file.path(folder, "122_day_continuous_vote_interactions.csv"), row.names = FALSE)
    plot_continuous_vote(auth, "authenticity_122_days_continuous_vote.png",
                         "Adjusted authenticity changes by county Trump vote share",
                         "Post minus pre (dictionary score)", "scored-review count")
    plot_continuous_vote(rating, "ratings_122_days_continuous_vote.png",
                         "Adjusted rating changes by county Trump vote share",
                         "Post minus pre (stars)", "review count")
    quit(save = "no")
}
if (length(args) == 2) {
    votes <- county_vote_shares(args[[2]])
    auth <- fit_vote_split(auth_data, "Authenticity", votes)
    rating <- fit_vote_split(rating_data, "Ratings", votes)
    means <- rbind(auth$means, rating$means)
    means$p[means$period != "Post minus pre"] <- NA_real_
    write.csv(means, file.path(folder, "122_day_vote_split_means.csv"), row.names = FALSE)
    write.csv(rbind(auth$contrasts, rating$contrasts),
              file.path(folder, "122_day_vote_split_regression_contrasts.csv"), row.names = FALSE)
    write.csv(rbind(auth$difference, rating$difference),
              file.path(folder, "122_day_majority_minus_minority_tests.csv"), row.names = FALSE)
    plot_vote_split(auth, "authenticity_122_days_vote_split.png",
                    "Review authenticity before and after the election",
                    "Mean authenticity dictionary score", NA_real_, "Difference in change (dictionary score)",
                    "scored-review count", 3)
    plot_vote_split(rating, "ratings_122_days_vote_split.png",
                    "Google ratings before and after the election",
                    "Mean Google review rating (stars)", 5, "Difference in change (stars)",
                    "review count", 2)
    quit(save = "no")
}
auth <- summarize(auth_data, "Authenticity")
rating <- summarize(rating_data, "Ratings")
all <- rbind(auth, rating)
all$p[all$period != "Post minus pre"] <- NA_real_
write.csv(all, file.path(folder, "122_day_group_means_and_changes.csv"), row.names = FALSE)
auth_contrasts <- adjusted_contrasts(auth_data, "Authenticity")
rating_contrasts <- adjusted_contrasts(rating_data, "Ratings")
write.csv(rbind(auth_contrasts, rating_contrasts),
          file.path(folder, "122_day_adjusted_regression_contrasts.csv"), row.names = FALSE)

plot_outcome(auth, auth_contrasts, "authenticity_122_days_with_regression.png",
             "Review authenticity before and after the election",
             "Mean authenticity dictionary score", NA_real_, "Difference in change (dictionary score)",
             "scored-review count", 3)
plot_outcome(rating, rating_contrasts, "ratings_122_days_with_regression.png",
             "Google ratings before and after the election",
             "Mean Google review rating (stars)", 5, "Difference in change (stars)",
             "review count", 2)
