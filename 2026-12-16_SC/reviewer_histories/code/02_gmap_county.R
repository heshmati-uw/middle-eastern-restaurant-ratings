# Map every business in the meta location files to a county FIPS code (point in polygon, 2018 Census county
# boundaries). Inputs and output live in the private workspace, outside the repo.
suppressMessages({library(data.table); library(sf)})
rh <- Sys.getenv("RHIST_DIR", "/home/claude/rhist"); priv <- Sys.getenv("PRIVATE_RH", "/home/claude/private_rh")
shp <- Sys.getenv("COUNTY_SHP", "/home/claude/rhcounty/cb_2018_us_county_500k.shp")
f <- list.files(rh, "^meta-.*\\.loc\\.csv\\.gz$", full.names = TRUE)
m <- rbindlist(lapply(f, fread, colClasses = c("character", "numeric", "numeric", "character")))
m <- unique(m[!is.na(lat) & !is.na(lon)], by = "gmap_id")
cat("businesses with coordinates:", nrow(m), "\n")
cty <- st_read(shp, quiet = TRUE)[, c("GEOID")]
sf_use_s2(FALSE)
pts <- st_as_sf(m, coords = c("lon", "lat"), crs = 4326)
pts <- st_transform(pts, st_crs(cty))
j <- st_join(pts, cty, join = st_within)
out <- data.table(gmap_id = j$gmap_id, county_fips = j$GEOID, cat1 = j$cat1)
out <- unique(out, by = "gmap_id")
cat("matched to a county:", sum(!is.na(out$county_fips)), "\n")
fwrite(out, file.path(priv, "gmap_county.csv.gz"))
