
const aviso = document.getElementById("aviso");

document.querySelectorAll("main button").forEach(function (boton) {

    boton.addEventListener("click", function () {

        const modulo = boton.dataset.nombre;

        switch (modulo) {

            case "Clientes":
                window.location.href = "clientes.html";
                break;

            case "Servicios":
                window.location.href = "servicios.html";
                break;

            case "Registrar atención":
                window.location.href = "atencion.html";
               break;

            case "Historial":
                window.location.href = "historial.html";
                break;

            case "Dashboard":
                window.location.href = "dashboard.html";
                break;

            default:
                aviso.textContent = "Módulo no encontrado";
        }

    });

});


