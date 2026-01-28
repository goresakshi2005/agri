// Chart.js Configuration and Custom Charts for Agri Assistant

class AgriCharts {
    constructor() {
        this.colors = {
            primary: '#28a745',
            secondary: '#6c757d',
            success: '#28a745',
            info: '#17a2b8',
            warning: '#ffc107',
            danger: '#dc3545',
            light: '#f8f9fa',
            dark: '#343a40'
        };
        
        this.chartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        };
    }

    /**
     * Create price comparison chart
     */
    createPriceChart(canvasId, data) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        const chartData = {
            labels: data.labels || ['Min', 'Avg', 'Max'],
            datasets: [{
                label: 'Price (INR/kg)',
                data: data.prices || [],
                backgroundColor: [
                    this.colors.danger + '80',
                    this.colors.primary + '80',
                    this.colors.warning + '80'
                ],
                borderColor: [
                    this.colors.danger,
                    this.colors.primary,
                    this.colors.warning
                ],
                borderWidth: 2
            }]
        };
        
        const options = {
            ...this.chartOptions,
            plugins: {
                ...this.chartOptions.plugins,
                title: {
                    display: true,
                    text: data.title || 'Price Comparison'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '₹' + value;
                        }
                    }
                }
            }
        };
        
        return new Chart(ctx, {
            type: 'bar',
            data: chartData,
            options: options
        });
    }

    /**
     * Create disease probability chart
     */
    createDiseaseChart(canvasId, diseases) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        const labels = diseases.map(d => d.name);
        const probabilities = diseases.map(d => d.probability);
        const colors = diseases.map((d, i) => {
            const hue = (i * 137) % 360; // Golden angle for color distribution
            return `hsl(${hue}, 70%, 60%)`;
        });
        
        const chartData = {
            labels: labels,
            datasets: [{
                label: 'Probability (%)',
                data: probabilities,
                backgroundColor: colors,
                borderColor: colors.map(c => c.replace('60%)', '40%)')),
                borderWidth: 1
            }]
        };
        
        const options = {
            ...this.chartOptions,
            indexAxis: 'y',
            plugins: {
                ...this.chartOptions.plugins,
                title: {
                    display: true,
                    text: 'Disease Probability Analysis'
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                        callback: function(value) {
                            return value + '%';
                        }
                    }
                }
            }
        };
        
        return new Chart(ctx, {
            type: 'bar',
            data: chartData,
            options: options
        });
    }

    /**
     * Create crop health timeline chart
     */
    createHealthTimelineChart(canvasId, timelineData) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        const chartData = {
            labels: timelineData.labels || ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
            datasets: [{
                label: 'Health Score',
                data: timelineData.scores || [],
                borderColor: this.colors.success,
                backgroundColor: this.colors.success + '20',
                fill: true,
                tension: 0.4
            }]
        };
        
        const options = {
            ...this.chartOptions,
            plugins: {
                ...this.chartOptions.plugins,
                title: {
                    display: true,
                    text: 'Crop Health Timeline'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                        callback: function(value) {
                            return value + '%';
                        }
                    }
                }
            }
        };
        
        return new Chart(ctx, {
            type: 'line',
            data: chartData,
            options: options
        });
    }

    /**
     * Create weather data chart
     */
    createWeatherChart(canvasId, weatherData) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        const chartData = {
            labels: weatherData.labels || ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            datasets: [
                {
                    label: 'Temperature (°C)',
                    data: weatherData.temperatures || [],
                    borderColor: this.colors.danger,
                    backgroundColor: this.colors.danger + '20',
                    yAxisID: 'y',
                    fill: true
                },
                {
                    label: 'Humidity (%)',
                    data: weatherData.humidity || [],
                    borderColor: this.colors.info,
                    backgroundColor: this.colors.info + '20',
                    yAxisID: 'y1',
                    fill: true
                }
            ]
        };
        
        const options = {
            ...this.chartOptions,
            plugins: {
                ...this.chartOptions.plugins,
                title: {
                    display: true,
                    text: 'Weekly Weather Forecast'
                }
            },
            scales: {
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    title: {
                        display: true,
                        text: 'Temperature (°C)'
                    }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    title: {
                        display: true,
                        text: 'Humidity (%)'
                    },
                    grid: {
                        drawOnChartArea: false
                    }
                }
            }
        };
        
        return new Chart(ctx, {
            type: 'line',
            data: chartData,
            options: options
        });
    }

    /**
     * Create soil moisture and pH chart
     */
    createSoilChart(canvasId, soilData) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        const chartData = {
            labels: soilData.labels || ['Zone 1', 'Zone 2', 'Zone 3', 'Zone 4'],
            datasets: [
                {
                    label: 'Soil Moisture (%)',
                    data: soilData.moisture || [],
                    backgroundColor: this.colors.info + '80',
                    borderColor: this.colors.info,
                    borderWidth: 1
                },
                {
                    label: 'Soil pH',
                    data: soilData.ph || [],
                    backgroundColor: this.colors.warning + '80',
                    borderColor: this.colors.warning,
                    borderWidth: 1,
                    yAxisID: 'y1'
                }
            ]
        };
        
        const options = {
            ...this.chartOptions,
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    title: {
                        display: true,
                        text: 'Moisture (%)'
                    }
                },
                y1: {
                    beginAtZero: true,
                    max: 14,
                    position: 'right',
                    title: {
                        display: true,
                        text: 'pH Level'
                    },
                    grid: {
                        drawOnChartArea: false
                    }
                }
            }
        };
        
        return new Chart(ctx, {
            type: 'bar',
            data: chartData,
            options: options
        });
    }

    /**
     * Create market trend chart
     */
    createMarketTrendChart(canvasId, trendData) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        const chartData = {
            labels: trendData.labels || ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
            datasets: [{
                label: 'Price Trend',
                data: trendData.prices || [],
                borderColor: this.colors.primary,
                backgroundColor: this.colors.primary + '20',
                fill: true,
                tension: 0.4
            }]
        };
        
        const options = {
            ...this.chartOptions,
            plugins: {
                ...this.chartOptions.plugins,
                title: {
                    display: true,
                    text: 'Market Price Trend (6 Months)'
                }
            },
            scales: {
                y: {
                    beginAtZero: false,
                    ticks: {
                        callback: function(value) {
                            return '₹' + value;
                        }
                    }
                }
            }
        };
        
        return new Chart(ctx, {
            type: 'line',
            data: chartData,
            options: options
        });
    }

    /**
     * Create crop yield prediction chart
     */
    createYieldChart(canvasId, yieldData) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        const chartData = {
            labels: yieldData.labels || ['Tomato', 'Potato', 'Onion', 'Wheat', 'Rice'],
            datasets: [{
                label: 'Expected Yield (tons/hectare)',
                data: yieldData.yields || [],
                backgroundColor: [
                    this.colors.success,
                    this.colors.primary,
                    this.colors.info,
                    this.colors.warning,
                    this.colors.danger
                ]
            }]
        };
        
        const options = {
            ...this.chartOptions,
            plugins: {
                ...this.chartOptions.plugins,
                title: {
                    display: true,
                    text: 'Crop Yield Prediction'
                }
            }
        };
        
        return new Chart(ctx, {
            type: 'pie',
            data: chartData,
            options: options
        });
    }

    /**
     * Create growth stage chart
     */
    createGrowthChart(canvasId, growthData) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        const chartData = {
            labels: growthData.stages || ['Seedling', 'Vegetative', 'Flowering', 'Fruiting'],
            datasets: [{
                label: 'Days Required',
                data: growthData.days || [],
                backgroundColor: [
                    this.colors.info,
                    this.colors.success,
                    this.colors.warning,
                    this.colors.primary
                ],
                borderWidth: 1
            }]
        };
        
        const options = {
            ...this.chartOptions,
            plugins: {
                ...this.chartOptions.plugins,
                title: {
                    display: true,
                    text: 'Crop Growth Stages'
                }
            }
        };
        
        return new Chart(ctx, {
            type: 'doughnut',
            data: chartData,
            options: options
        });
    }

    /**
     * Create multi-commodity price comparison
     */
    createMultiCommodityChart(canvasId, commoditiesData) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        const chartData = {
            labels: commoditiesData.commodities || [],
            datasets: [{
                label: 'Current Price (INR/kg)',
                data: commoditiesData.prices || [],
                backgroundColor: this.colors.primary + '80',
                borderColor: this.colors.primary,
                borderWidth: 2
            }]
        };
        
        const options = {
            ...this.chartOptions,
            indexAxis: 'y',
            plugins: {
                ...this.chartOptions.plugins,
                title: {
                    display: true,
                    text: 'Multi-Commodity Price Comparison'
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '₹' + value;
                        }
                    }
                }
            }
        };
        
        return new Chart(ctx, {
            type: 'bar',
            data: chartData,
            options: options
        });
    }

    /**
     * Update chart with new data
     */
    updateChart(chart, newData) {
        chart.data.datasets.forEach((dataset, i) => {
            if (newData[i]) {
                dataset.data = newData[i];
            }
        });
        
        if (newData.labels) {
            chart.data.labels = newData.labels;
        }
        
        chart.update();
    }

    /**
     * Destroy chart instance
     */
    destroyChart(chart) {
        if (chart) {
            chart.destroy();
        }
    }

    /**
     * Export chart as image
     */
    exportChart(chart, filename = 'chart') {
        const link = document.createElement('a');
        link.download = `${filename}.png`;
        link.href = chart.toBase64Image();
        link.click();
    }

    /**
     * Initialize all charts on page
     */
    initAllCharts() {
        // Find all canvas elements with data-chart attribute
        const chartCanvases = document.querySelectorAll('[data-chart]');
        
        chartCanvases.forEach(canvas => {
            const chartType = canvas.getAttribute('data-chart');
            const chartData = JSON.parse(canvas.getAttribute('data-chart-data') || '{}');
            
            switch(chartType) {
                case 'price':
                    this.createPriceChart(canvas.id, chartData);
                    break;
                case 'disease':
                    this.createDiseaseChart(canvas.id, chartData);
                    break;
                case 'health-timeline':
                    this.createHealthTimelineChart(canvas.id, chartData);
                    break;
                case 'weather':
                    this.createWeatherChart(canvas.id, chartData);
                    break;
                case 'soil':
                    this.createSoilChart(canvas.id, chartData);
                    break;
                case 'market-trend':
                    this.createMarketTrendChart(canvas.id, chartData);
                    break;
                case 'yield':
                    this.createYieldChart(canvas.id, chartData);
                    break;
                case 'growth':
                    this.createGrowthChart(canvas.id, chartData);
                    break;
                case 'multi-commodity':
                    this.createMultiCommodityChart(canvas.id, chartData);
                    break;
            }
        });
    }
}

// Initialize AgriCharts when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.agriCharts = new AgriCharts();
    window.agriCharts.initAllCharts();
});

// Export for module usage
if (typeof module !== 'undefined' && module.exports) {
    module.exports = AgriCharts;
}