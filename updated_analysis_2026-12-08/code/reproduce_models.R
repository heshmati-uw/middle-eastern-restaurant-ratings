# Run from the dated folder. The optional first argument selects rebuilt model inputs.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) <= 2)
input <- if (length(args)) args[[1]] else "model_inputs"
out <- if (length(args) == 2) args[[2]] else "reproduced"
vote_file <- "reference/inputs/medsl-countypres-2000-2016.csv"
base <- file.path(out, "baseline_and_appendix")
six <- file.path(out, "six_week_pretrends")
summary <- file.path(out, "tables")
dir.create(base, recursive = TRUE, showWarnings = FALSE)
dir.create(six, recursive = TRUE, showWarnings = FALSE)
for (name in c("ratings_pairs.csv", "authenticity_pairs.csv", "restaurant_event_blocks.csv", "weekly_rating_means.csv")) {
    stopifnot(file.copy(file.path(input, name), base, overwrite = TRUE))
}
stopifnot(file.copy(file.path(input, "restaurant_six_week_blocks.csv"), six, overwrite = TRUE))

run <- function(script, ...) {
    arguments <- shQuote(c(file.path("code", script), ...))
    status <- system2(file.path(R.home("bin"), "Rscript"), arguments)
    if (status != 0) stop(script, " failed with exit code ", status)
}
baseline_script <- "plot_122_day_figures_2026_12_04.R"
run(baseline_script, base, vote_file, "--two-group-no-fe")
run(baseline_script, base, "--authenticity-restaurants")
run(baseline_script, base, vote_file, "--event-study")
run(baseline_script, base, "--pretrends-slide-assets")
run(baseline_script, base, vote_file, "--pre-event-share-profiles")
run("plot_six_week_pretrends_2026_12_08.R", six, vote_file)
run("descriptive_tables.R", input, vote_file, summary)

check <- function(generated, saved) {
    actual <- read.csv(generated)
    expected <- read.csv(saved)
    if (!isTRUE(all.equal(actual, expected, tolerance = 1e-8))) {
        stop("Reproduced results differ from ", saved)
    }
}
for (name in c("122_day_two_group_rating_regression_no_county_fe.csv",
               "authenticity_122_day_means_restaurant_clustered.csv",
               "authenticity_122_day_bracket_tests_restaurant_clustered.csv")) {
    check(file.path(base, name), file.path("results", "baseline", name))
}
for (name in c("event_study_tests.csv", "pre_event_gap_by_vote_share.csv")) {
    check(file.path(base, name), file.path("results", "appendix", name))
}
for (name in c("six_week_joint_pretrend_tests.csv", "six_week_gap_at_selected_vote_shares.csv")) {
    check(file.path(six, name), file.path("results", "pretrends", name))
}
message("Baseline, authenticity, and both pre-trend analyses match the saved estimates.")
