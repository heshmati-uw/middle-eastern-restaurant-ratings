# Recreate the two-panel pilot survey exhibit directly from the Qualtrics export.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2)
source_file <- args[1]
output_file <- args[2]

attributes <- c(MENA = "Middle Eastern ancestry", EUROPE = "European ancestry",
                WHITE = "Perceived as White")
choice_columns <- paste0("CUISINE_SORT_", 0:4, "_GROUP")
choice_labels <- c("Middle Eastern", "Mediterranean", "Both", "Neither", "Not sure")
rating_columns <- as.vector(outer(names(attributes), 1:2, paste, sep = "_"))
needed <- c("Finished", rating_columns, choice_columns)
headers <- names(read.csv(source_file, nrows = 0, check.names = FALSE, encoding = "UTF-8"))
stopifnot(all(needed %in% headers))
columns <- ifelse(headers %in% needed, "character", "NULL")
export <- read.csv(source_file, colClasses = columns, check.names = FALSE, encoding = "UTF-8",
                   na.strings = "")
stopifnot(all(endsWith(unlist(export[1, paste0(names(attributes), "_1")]), "Middle Eastern restaurants")),
          all(endsWith(unlist(export[1, paste0(names(attributes), "_2")]), "Mediterranean restaurants")),
          all(endsWith(unlist(export[1, choice_columns]), choice_labels)))
respondents <- export[-c(1, 2), needed]
respondents <- respondents[tolower(respondents$Finished) == "true", ]
stopifnot(nrow(respondents) == 101)

ratings <- lapply(respondents[rating_columns], function(values) {
    values[values == "Not at all"] <- "1"
    values[values == "Very strongly"] <- "7"
    scores <- as.numeric(values)
    stopifnot(all(scores %in% 1:7))
    scores
})
means <- cbind(ME = vapply(ratings[paste0(names(attributes), "_1")], mean, numeric(1)),
               MED = vapply(ratings[paste0(names(attributes), "_2")], mean, numeric(1)))

assignments <- do.call(rbind, lapply(seq_along(choice_columns), function(index) {
    answers <- respondents[[choice_columns[index]]]
    entries <- strsplit(ifelse(is.na(answers), "", answers), ",", fixed = TRUE)
    data.frame(response = rep(seq_along(answers), lengths(entries)),
               cuisine = trimws(unlist(entries)), choice = choice_labels[index])
}))
stopifnot(nrow(assignments) == 12L * nrow(respondents),
          !anyDuplicated(assignments[c("response", "cuisine")]),
          all(table(assignments$response) == 12L))
counts <- with(assignments, table(cuisine, factor(choice, levels = choice_labels)))
stopifnot(all(rowSums(counts) == nrow(respondents)))
shares <- 100 * counts / rowSums(counts)
cuisines <- names(sort(shares[, "Middle Eastern"], decreasing = TRUE))
bars <- cbind(shares[cuisines, 1:3, drop = FALSE],
              "Neither / not sure" = rowSums(shares[cuisines, 4:5, drop = FALSE]))

reference_dir <- file.path(dirname(dirname(source_file)), "outputs")
archived_means <- read.csv(file.path(reference_dir, "pilot_associations.csv"))
archived_shares <- read.csv(file.path(reference_dir, "pilot_cuisine_sort.csv"), check.names = FALSE)
archive_rows <- match(c("Owners of Middle Eastern ancestry", "Owners of European ancestry",
                        "Owners perceived as racially White"), archived_means$association)
stopifnot(isTRUE(all.equal(unname(means), unname(as.matrix(archived_means[archive_rows,
    c("mean_middle_eastern", "mean_mediterranean")])), tolerance = 1e-12)),
    isTRUE(all.equal(as.numeric(shares), as.numeric(as.matrix(archived_shares[
        match(rownames(shares), archived_shares$cuisine), choice_labels])), tolerance = 1e-12)))
print(round(means, 2))
print(round(bars, 1))
for (attribute in names(attributes)) {
    print(t.test(ratings[[paste0(attribute, "_2")]], ratings[[paste0(attribute, "_1")]], paired = TRUE))
}

ink <- "#24242A"
muted <- "#585960"
colors <- c("#7A0019", "#FFCC33", "#8B8D94", "#DDDEE2")
left <- .255
right <- .935
x_mean <- function(value) left + (right - left) * (value - 1) / 6
x_share <- function(value) left + (right - left) * value / 100
write_text <- function(label, x, y, size, align = "left", color = ink, bold = FALSE) {
    grid::grid.text(label, x = x, y = y, just = c(align, "centre"),
                    gp = grid::gpar(fontsize = size, col = color, fontface = if (bold) "bold" else "plain"))
}
line <- function(x0, y0, x1, y1, color, width = 1) {
    grid::grid.segments(x0, y0, x1, y1, gp = grid::gpar(col = color, lwd = width))
}
dot <- function(x, y, color) {
    grid::grid.points(x, y, default.units = "npc", pch = 19, size = grid::unit(3.1, "mm"),
                      gp = grid::gpar(col = color))
}
area <- function(x0, x1, y, height, color) {
    grid::grid.rect(x = x0, y = y, width = x1 - x0, height = height, just = c("left", "centre"),
                    gp = grid::gpar(fill = color, col = NA))
}

png(output_file, width = 1900, height = 2050, res = 225, bg = "white",
    type = if (capabilities("cairo")) "cairo" else "windows")
grid::grid.newpage()
write_text("A. Perceived owner characteristics", .055, .943, 16, bold = TRUE)
dot(.625, .943, colors[1])
write_text("Middle Eastern", .641, .943, 10.5)
dot(.801, .943, colors[2])
write_text("Mediterranean", .817, .943, 10.5)

axis_y <- .602
for (tick in 1:7) {
    x <- x_mean(tick)
    line(x, axis_y, x, .885, "#E9E9ED", .9)
    line(x, axis_y, x, axis_y - .008, ink)
    write_text(tick, x, axis_y - .025, 10.5, "centre", muted)
}
line(left, axis_y, right, axis_y, ink)
y <- c(.845, .755, .665)
for (row in seq_along(y)) {
    write_text(attributes[row], left - .020, y[row], 11.5, "right")
    line(x_mean(means[row, 1]), y[row], x_mean(means[row, 2]), y[row], "#A3A3AC", 1.8)
    for (group in 1:2) {
        x <- x_mean(means[row, group])
        dot(x, y[row], colors[group])
        write_text(sprintf("%.2f", means[row, group]), x, y[row] + .034, 10, "centre",
                   if (group == 1) colors[1] else "#775717", TRUE)
    }
}
write_text("Mean perceived association (1 = not at all, 7 = very strongly)",
           (left + right) / 2, .541, 11, "centre", muted)

write_text("B. How respondents classified national cuisines", .055, .489, 16, bold = TRUE)
axis_y <- .143
for (tick in seq(0, 100, 20)) {
    x <- x_share(tick)
    line(x, axis_y, x, .457, "#E9E9ED", .9)
    line(x, axis_y, x, axis_y - .007, ink)
    write_text(tick, x, axis_y - .022, 10.5, "centre", muted)
}
line(left, axis_y, right, axis_y, ink)
y <- seq(.438, .168, length.out = length(cuisines))
for (row in seq_along(y)) {
    write_text(cuisines[row], left - .020, y[row], 11.5, "right")
    ends <- c(0, cumsum(bars[row, ]))
    for (group in seq_len(ncol(bars))) {
        proportion <- bars[row, group]
        if (proportion == 0) next
        start <- x_share(ends[group])
        end <- x_share(ends[group + 1])
        area(start, end, y[row], .019, colors[group])
        if (proportion >= 12) {
            write_text(sprintf("%.1f%%", proportion), (start + end) / 2, y[row], 9.4,
                       "centre", if (group == 1) "white" else ink, TRUE)
        }
    }
}
write_text("Share of respondents (%)", (left + right) / 2, .096, 11, "centre", muted)
legend_x <- c(.186, .355, .543, .633)
for (group in seq_len(ncol(bars))) {
    area(legend_x[group], legend_x[group] + .022, .060, .012, colors[group])
    write_text(colnames(bars)[group], legend_x[group] + .030, .060, 10)
}
write_text("Prolific pilot, November 2026 (N = 101). All 12 cuisines shown.",
           .055, .022, 9, color = muted)
invisible(dev.off())
