fetch("/api/progress")
    .then(response => response.json())
    .then(data => {
        const ctx = document.getElementById("progressChart");

        new Chart(ctx, {
            type: "bar",
            data: {
                labels: data.labels,
                datasets: [{
                    label: "Study Minutes",
                    data: data.values,
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    })
    .catch(error => console.error("Dashboard chart error:", error));
