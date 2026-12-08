# Restaurant-level descriptives and Pearson correlations for methods Tables A1–A4.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 3)
inputs <- args[[1]]
vote_file <- args[[2]]
output <- args[[3]]
dir.create(output, recursive = TRUE, showWarnings = FALSE)

votes <- read.csv(vote_file)
votes <- subset(votes, year == 2016 & !is.na(FIPS))
votes$FIPS[votes$FIPS == 36000] <- 29095
totals <- with(votes, tapply(candidatevotes, FIPS, sum, na.rm = TRUE))
trump <- subset(votes, candidate == "Donald Trump")
trump_totals <- with(trump, tapply(candidatevotes, FIPS, sum, na.rm = TRUE))
share <- trump_totals / totals[names(trump_totals)]

ratings <- read.csv(file.path(inputs, "ratings_pairs.csv"))
ratings <- ratings[ratings$group %in% c("ME", "WPME"), ]
ratings$trump_share_pct <- 100 * unname(share[as.character(ratings$county)])
ratings <- ratings[is.finite(ratings$trump_share_pct), ]
ratings$wpme <- as.integer(ratings$group == "WPME")
ratings$rating_change <- ratings$mean_post - ratings$mean_pre
ratings$log_count_change <- log(ratings$reviews_post) - log(ratings$reviews_pre)
ratings$wpme_vote10 <- ratings$wpme * (ratings$trump_share_pct - 40) / 10
stopifnot(nrow(ratings) == 1741L, length(unique(ratings$county)) == 336L,
          sum(ratings$reviews_pre + ratings$reviews_post) == 62164)
rating_variables <- c("mean_pre", "mean_post", "rating_change", "reviews_pre", "reviews_post",
                      "log_count_change", "trump_share_pct")

summarize <- function(data, group, variables) {
    data.frame(group = group, measure = variables, mean = vapply(data[variables], mean, numeric(1)),
               sd = vapply(data[variables], sd, numeric(1)), row.names = NULL)
}
ratings_by_group <- list(All = ratings, ME = subset(ratings, group == "ME"),
                         WPME = subset(ratings, group == "WPME"))
write.csv(do.call(rbind, Map(summarize, ratings_by_group, names(ratings_by_group),
                           MoreArgs = list(variables = rating_variables))),
          file.path(output, "A1_ratings_descriptives.csv"), row.names = FALSE)
write.csv(do.call(rbind, lapply(ratings_by_group, function(data) {
    data.frame(restaurants = nrow(data), counties = length(unique(data$county)),
               reviews_pre = sum(data$reviews_pre), reviews_post = sum(data$reviews_post))
})), file.path(output, "A1_ratings_counts.csv"))
write.csv(cor(ratings[c("wpme", "trump_share_pct", head(rating_variables, 6), "wpme_vote10")]),
          file.path(output, "A2_ratings_correlations.csv"))

auth <- read.csv(file.path(inputs, "authenticity_pairs.csv"))
auth$wpme <- as.integer(auth$group == "WPME")
auth$me <- as.integer(auth$group == "ME")
auth$change <- auth$mean_post - auth$mean_pre
stopifnot(all(table(auth$group)[c("ME", "WPME", "MED")] == c(548, 891, 881)))
auth_by_group <- split(auth, auth$group)
write.csv(do.call(rbind, Map(summarize, auth_by_group, names(auth_by_group),
                           MoreArgs = list(variables = c("mean_pre", "mean_post", "change")))),
          file.path(output, "A3_authenticity_descriptives.csv"), row.names = FALSE)
write.csv(do.call(rbind, lapply(auth_by_group, function(data) {
    data.frame(restaurants = nrow(data), scored_reviews_pre = sum(data$reviews_pre),
               scored_reviews_post = sum(data$reviews_post))
})), file.path(output, "A3_authenticity_counts.csv"))
write.csv(cor(auth[c("wpme", "me", "mean_pre", "mean_post", "change")]),
          file.path(output, "A4_authenticity_correlations.csv"))
