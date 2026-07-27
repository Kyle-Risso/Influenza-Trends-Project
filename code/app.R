##--- import headers
library(shiny)
library(shinydashboard)
library(dplyr)
library(ggplot2)
library(viridis)
library(sf)

##--- set current directory to parent directory
get_parent_directory <- function() {
  current_dir <- dirname(rstudioapi::getActiveDocumentContext()$path)
  parent_dir <- dirname(current_dir)
  return(parent_dir)
}
setwd(get_parent_directory())

##--- read the data
INFPOP <- read.csv("data/infections_vs_pop.csv")                             # infection count by state population data
INFCNT <- read.csv("data/infections_vs_county_pop.csv")                      # infection count by county population data
wa_counties <- st_read("data/WA_County_Boundaries/WA_County_Boundaries.shp") # Washington State county division map
age_demographic_plot <- source("code/demographic_age_model.R")               # age demographic clustering model

##--- preprocess the data
INFCNT$Close = INFCNT$Close * 100

##--- merge INFCNT with wa_counties on County/JURISDIC_2
merged_data <- merge(wa_counties, INFCNT, by.x = "JURISDIC_2", by.y = "County")
merged_data <- merged_data %>% arrange(Date) 
merged_data$State_Volume <- INFPOP$Volume[match(merged_data$Date, INFPOP$Date)]

##--- calculate min and max close values
min_close <- min(merged_data$Close)
max_close <- max(merged_data$Close)

##--- define the UI
ui <- dashboardPage(
  dashboardHeader(title = "Project 6 - Team 2"),
  dashboardSidebar(
    sidebarMenu(
      menuItem("Overview", tabName = "overview", icon = icon("info-circle")),
      menuItem("Geospatial Time-Series Analysis", tabName = "graphics", icon = icon("chart-bar")),
      menuItem("Demographics Analysis", tabName = "demographic", icon = icon("users"))
    )
  ),
  dashboardBody(
    tabItems(
      tabItem(tabName = "overview",
              fluidRow(
                column(12)
              )
      ),
      tabItem(tabName = "graphics",
              fluidRow(
                column(12, align = "center",
                       plotOutput("heatmap")
                ),
                column(8, offset = 2, align = "center", style = "margin-top: 25px;",
                       sliderInput("slider", "Week Selector:",
                                   min = 39,
                                   max = nrow(merged_data),
                                   value = 39,
                                   step = 39,
                                   width = "100%")
                )
              )
      ),
      tabItem(tabName = "demographic",
              fluidRow(
                column(12, align = "center", style = "margin-top: 25px;",
                       plotOutput("demographicPlot", width = "auto", height = length("demographicPlot")*24/length("demographicPlot")*32)
                ),
                column(12, align = "center", style = "margin-top: 25px;",
                       actionButton("runDemographic", "Run Influenza Demographics Analysis", class = "btn-success")
                )
              )
      )
    )
  )
)

##--- define the server logic
server <- function(input, output, session) {
  ##--- set the server margins
  # par(mar = c(1, 1, 1, 1))  # Set margins to 1 inch on all sides
  
  ##--- create reactive index for the merged_data
  selected_data <- reactive({
    i <- input$slider
    data.frame(
      Date = paste("Date:", as.character(as.POSIXct(merged_data$Date, format = "%Y-%m-%d")[i])),
      Volume = paste("Statewide\nInfection Count:\n", as.character(merged_data$State_Volume[i]))
    )
  })
  
  ##--- plot the INFCNT map
  output$heatmap <- renderPlot({
    plot_data <- selected_data()
    
    ##--- filter merged_data based on the slider input
    filtered_data <- merged_data[merged_data$Date == merged_data$Date[input$slider], ]
    
    ggplot() +
      geom_sf(data = filtered_data, mapping = aes(fill = Close), color = "#000000") +
      scale_x_continuous(labels = scales::number_format(scale = 1e-6), name = plot_data$Date) +
      scale_y_continuous(expand = c(0.1, 0), name = plot_data$Volume) +
      scale_fill_viridis(
        name = "Infection Rate Level",
        limits = c(min_close, max_close),
        trans = "log",
        labels = scales::percent_format(scale = 1, accuracy = 0.00001)
      ) +
      labs(title = "Influenza Infections vs Washington State Population") +
      theme(
        axis.line = element_blank(),
        axis.text.x = element_blank(),
        axis.text.y = element_blank(),
        axis.title.x = element_text(size = 18, hjust = 0.5),
        axis.title.y = element_text(size = 18, angle = 0, vjust = 0.5),
        axis.ticks = element_blank(),
        plot.title = element_text(size = 24, face = "bold", hjust = 0.5),
        legend.position = "right",
        legend.justification = "center",
        panel.grid.major = element_blank(),
        panel.grid.minor = element_blank(),
        panel.background = element_rect(fill = "#EEEEEE")
      )
  })
  
  ##--- run demographic analysis and display plot
  observeEvent(input$runDemographic, {
    age_demographic_plot <- age_demographic_plot$value
    output$demographicPlot <- renderPlot({
      age_demographic_plot
    })
  })
}

##-- run the shiny app
shinyApp(ui, server)

