# Static listing thumbnail, built from the same results as the post's first
# figure so the two cannot drift.
suppressPackageStartupMessages(library(jsonlite))
root <- "posts/thierry-henry-november-dip"
res <- fromJSON(file.path(root, "data", "results.json"))
cv <- res$curve

stopifnot(nrow(cv) >= 9, 11 %in% cv$month, all(cv$month %in% 1:12))

ink <- "#57606a"
grey <- "#b8c0c9"
teal <- "#0f766e"
nov <- cv$month == 11

png(file.path(root, "thumbnail.png"), width = 800, height = 500, res = 120)
par(mar = c(3, 3.5, 2.5, 1), family = "sans", col.axis = ink, col.lab = ink,
    fg = "#d7dce1", bty = "n")

plot(cv$month, cv$mean_deviation, type = "n",
     xlim = c(0.7, 12.3), ylim = range(c(cv$lo, cv$hi)) * 1.15,
     xaxt = "n", yaxt = "n", xlab = "", ylab = "")
rect(10.6, par("usr")[3], 11.4, par("usr")[4], col = "#e8f1ef", border = NA)
segments(cv$month, cv$lo, cv$month, cv$hi, col = ifelse(nov, teal, grey), lwd = 2)
points(cv$month, cv$mean_deviation, pch = 21, cex = 1.6,
       bg = ifelse(nov, teal, "white"), col = ifelse(nov, teal, grey), lwd = 2)
abline(h = 0, col = ink, lty = 3, lwd = 1)
axis(1, at = 1:12, labels = month.abb, tick = FALSE, cex.axis = 0.85,
     mgp = c(0, 0.8, 0))
axis(2, las = 1, tick = FALSE, cex.axis = 0.8, mgp = c(0, 0.8, 0))
mtext("rating points from the player's own season average", side = 2,
      line = 2.1, cex = 0.7, col = ink)
mtext("November", side = 3, at = 11, line = 0.2, cex = 0.8, col = teal,
      font = 2)
dev.off()
