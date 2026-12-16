# Step 4. Plots of monthly topic shares and star shares by group, from ../results/monthly_topics.csv (aggregate data only).
# Usage: Rscript 04_plots.R      Writes ../results/fig_*.png
# Lines are 3-month centered moving averages, weighted by review counts. Dashed lines mark 2016-11-08 and 2017-01-27.
suppressMessages({library(data.table); library(ggplot2)})
here <- dirname(normalizePath(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE))))
out <- file.path(dirname(here), "results")
m <- fread(file.path(out, "monthly_topics.csv"))
m[, date := as.Date(paste0(month, "-15"))]
setorder(m, group, tercile, date)
topics <- c("me_dish", "med_dish", "no_dish", "owner_staff", "identity", "religion", "alcohol", "authenticity",
            "politics", "discrimination", "service", "price", "ambiance")
labels <- c(me_dish = "Distinctive ME dish", med_dish = "Familiar Mediterranean dish", no_dish = "No ME or Mediterranean dish named",
            owner_staff = "Owner, staff or family", identity = "National or regional identity label", religion = "Religion or halal",
            alcohol = "Alcohol", authenticity = "Authenticity language", politics = "Explicit politics", discrimination = "Discrimination or racism", service = "Service",
            price = "Price or value", ambiance = "Ambiance", star1 = "Share of 1-star reviews", star5 = "Share of 5-star reviews")
roll <- function(v, w) { n <- length(v); sapply(seq_len(n), function(i) { j <- max(1, i - 1):min(n, i + 1); sum(v[j] * w[j], na.rm = TRUE) / sum(w[j][!is.na(v[j])]) }) }
long <- rbind(
  melt(m, id.vars = c("group", "tercile", "date", "reviews_with_text"), measure.vars = paste0("share_", topics))[, `:=`(var = sub("share_", "", variable), w = reviews_with_text)],
  melt(m, id.vars = c("group", "tercile", "date", "reviews"), measure.vars = c("star1", "star5"))[, `:=`(var = as.character(variable), w = reviews)],
  fill = TRUE)
long[, smooth := roll(value, w), by = .(group, tercile, var)]
long[, group := factor(group, c("ME", "MED", "MED: WPME only", "AM"), c("Middle Eastern (all)", "Mediterranean (all)", "Mediterranean: WPME only", "American"))]
long[, tercile := factor(tercile, c("all", "low", "mid", "high"), c("All counties", "Low Trump share", "Middle Trump share", "High Trump share"))]
long <- long[date >= as.Date("2015-04-01") & date <= as.Date("2018-09-30")]
ev <- geom_vline(xintercept = as.Date(c("2016-11-08", "2017-01-27")), linetype = "dashed", colour = "grey40")
cols <- c("Middle Eastern (all)" = "#C0392B", "Mediterranean (all)" = "#2471A3", "Mediterranean: WPME only" = "#7FB3D5", "American" = "grey45")
base <- list(ev, geom_line(linewidth = .6), scale_colour_manual(values = cols), labs(x = NULL, colour = NULL),
             theme_minimal(base_size = 10), theme(legend.position = "bottom"))
# Overview: every topic, all counties
p <- ggplot(long[tercile == "All counties" & var %in% c(topics, "star1", "star5")], aes(date, smooth, colour = group)) + base +
  facet_wrap(~ factor(var, names(labels), labels), scales = "free_y", ncol = 4) + labs(y = "Share of reviews (3-month moving average)")
ggsave(file.path(out, "fig_topics_all_counties.png"), p, width = 12, height = 10, dpi = 130, bg = "white")
# By Trump-share tercile, one figure per topic
for (v in c(topics, "star1", "star5")) {
  p <- ggplot(long[var == v & tercile != "All counties"], aes(date, smooth, colour = group)) + base +
    facet_wrap(~tercile, ncol = 3) + labs(y = "Share of reviews", title = labels[[v]])
  ggsave(file.path(out, sprintf("fig_tercile_%s.png", v)), p, width = 11, height = 3.8, dpi = 130, bg = "white")
}
# Review volume: reviews per restaurant per month, all counties
vol <- m[tercile == "all", .(group, date, per_rest = reviews / restaurants)]
p <- ggplot(vol[date >= as.Date("2015-04-01") & date <= as.Date("2018-09-30")], aes(date, per_rest, colour = factor(group, c("ME", "MED", "MED: WPME only", "AM"), names(cols)))) + base +
  labs(y = "Reviews per reviewed restaurant per month")
ggsave(file.path(out, "fig_review_volume.png"), p, width = 8, height = 4, dpi = 130, bg = "white")
cat("plots written\n")
