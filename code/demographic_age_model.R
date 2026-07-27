#+----------------------------------------------------------------------------+
#|                                                                Cluster.Rmd |
#|                                    Copyright 2024, Halina Kuczynski, P6-T2 |
#|                       https://gitlab.eecs.wsu.edu/data_424_2024/team_p6_t2 |
#+----------------------------------------------------------------------------+

##--- include headers
library(ggplot2)
library(ggdendro)
library(plyr)
library(zoo)
library(cluster)
library(scales)

##--- set current directory to parent directory
get_parent_directory <- function() {
  current_dir <- dirname(rstudioapi::getActiveDocumentContext()$path)
  parent_dir <- dirname(current_dir)
  return(parent_dir)
}
setwd(get_parent_directory())

##--- read the data
df_age = read.csv("data/final_age_data.csv") # directory to the dataset

##--- preprocess the data
df_age$Demographic <- as.factor(gsub("Ages|Age", "", df_age$Demographic)) # get the age demographic data
df_numeric <- as.matrix(sapply(df_age[6], as.numeric))                    # convert infection count column to numeric
d_dist <- daisy(df_numeric, metric = "gower", weights = c(1))             # calculate distance using custom distance metric
labels <- df_age$Demographic

##--- cluster data using average linkage
k <- 11                                                                # set height (k) to cut tree height
hc <- hclust(d_dist, method = "average")                               # cluster data
dhc <- as.dendrogram(hc, hang = 0.1)                                   # create dendrogram object from clustered data
hc$labels <- df_age$Demographic[order.dendrogram(dhc)]                 # retrieve demographic labels
ddata <- dendro_data(dhc, type = "rectangle")                          # convert dendrogram object to chart object
clusters <- cutree(hc, k = k)                                          # cut dendrogram at height k
clusters_df <- data.frame(label = names(clusters), cluster = clusters) # assign labels to clusters

##--- split the dendrogram into vertical colored sections
height <- unique(ddata$segments$y)[order(unique(ddata$segments$y), decreasing = TRUE)]                     # get tree height
k_height <- mean(c(height[k], height[k - 1]))                                                              # find cut height
ddata$segments$line <- ifelse(ddata$segments$y == ddata$segments$yend & ddata$segments$y > k_height, 1, 2) # cut dendrogram at cut height
ddata$segments$line <- ifelse(ddata$segments$yend > k_height, 1, ddata$segments$line)                      # adjust split lines

##--- label the clusters
ddata$segments$cluster <- c(-1, diff(ddata$segments$line))                                                                     # identify dendrogram lines at -1 horizontal
change <- which(ddata$segments$cluster == 1)                                                                                   # detect changes from lines at -1 to 1 horizontal
for (i in 1:k) ddata$segments$cluster[change[i]] = i + 1                                                                       # update cluster labels horizontally
ddata$segments$cluster <- ifelse(ddata$segments$line == 1, 1, ifelse(ddata$segments$cluster == 0, NA, ddata$segments$cluster)) # adjust cluster labels
ddata$segments$cluster <- na.locf(ddata$segments$cluster)                                                                      # carry forward N/A clusters

##--- check for consistent number assignments between dendrogram segments and labels
clusters_df$label <- factor(clusters_df$label, levels = levels(ddata$labels$label))                            # assign cluster labels to clusters
clusters_df <- arrange(clusters_df, label)                                                                     # reorganize cluster labels
clusters_df$cluster <- factor((clusters_df$cluster), levels = unique(clusters_df$cluster), labels = (1:k) + 1) # factorize clusters for proper division 
ddata[["labels"]] <- merge(ddata[["labels"]], clusters_df, by = "label")                                       # merge demographic labels with dendrogram data

##--- define positions for cluster labels
n_rle <- rle(ddata$segments$cluster) # run-length encoding for clusters
N <- cumsum(n_rle$lengths)           # cumulative sum of cluster lengths
N <- N[seq(1, length(N), 2)] + 1     # select every other position for labeling
N_df <- ddata$segments[N, ]          # subset dendrogram segments for labeling
N_df$cluster <- N_df$cluster - 1     # adjust cluster labels for labeling positions

##--- plot the output dendrogram with adjusted label positions and transformation range
demographic_age_model <- ggplot() + 
  geom_segment(data = segment(ddata), aes(x = x, y = y, xend = xend, yend = yend, size = factor(line), colour = factor(cluster)), lineend = "square") + 
  scale_colour_manual(values = c("#B0C0C0", rainbow(k)), name = "Cluster") +
  scale_size_manual(values = c(0.2, 1.0)) +
  geom_text(data = N_df, aes(x = x, y = y, label = factor(cluster), colour = factor(cluster + 1)), hjust = 1.5) +
  geom_text(data = label(ddata), aes(x, y, label = label, colour = factor(cluster)), hjust = -0.2, size = 3) +
  scale_y_continuous(trans = "log2", labels = scales::number_format(accuracy = 0.00001)) +
  labs(
    x = "Cluster (k)",
    y = "Height (log)",
    title = "Influenza Infections vs Age Demographic"
  ) +
  theme(axis.line = element_blank(),
        panel.grid.major = element_blank(), 
        panel.grid.minor = element_blank(),  
        panel.background = element_rect(fill = "#202020"),
        legend.position = "right",
        axis.title = element_text(size = 18),
        axis.text = element_text(size = 14),
        legend.text = element_text(size = 18),
        plot.title = element_text(size = 24, hjust = 0.5))

##--- display the model
demographic_age_model

