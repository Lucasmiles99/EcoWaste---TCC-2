document.addEventListener("DOMContentLoaded", function () {

    const elementoGrafico = document.getElementById("graficoEcopontos");

    if (!elementoGrafico) {
        return;
    }

    const dadosGrafico = JSON.parse(
        elementoGrafico.dataset.valores
    );

    const grafico = new Chart(elementoGrafico, {
        type: "pie",

        data: {
            labels: [
                "Com ecopontos",
                "Sem ecopontos",
                "Não informados"
            ],

            datasets: [{
                data: [
                    dadosGrafico.com_ecopontos,
                    dadosGrafico.sem_ecopontos,
                    dadosGrafico.nao_informados
                ],

                backgroundColor: [
                    "#32875c",
                    "#d99a46",
                    "#d7dfe0"
                ],

                borderColor: "#ffffff",
                borderWidth: 2
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    position: "bottom",

                    labels: {
                        padding: 18,
                        usePointStyle: true,
                        font: {
                            size: 12
                        }
                    }
                },

                tooltip: {
                    callbacks: {
                        label: function (context) {
                            return context.label + ": " + context.raw + " município(s)";
                        }
                    }
                }
            }
        }
    });

});