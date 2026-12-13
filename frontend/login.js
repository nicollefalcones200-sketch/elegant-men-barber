const formulario = document.getElementById("formLogin");
const mensaje = document.getElementById("mensaje");

formulario.addEventListener("submit", function (evento) {
  evento.preventDefault(); // evita que la página se recargue

  const usuario = document.getElementById("usuario").value.trim();
  const clave = document.getElementById("clave").value;

  // Datos de PRUEBA. Luego se validan en el servidor contra MySQL.
  if (usuario === "admin" && clave === "1234") {
    mensaje.style.color = "green";
    mensaje.textContent = "Bienvenido, " + usuario;
    window.location.href = "menu.html"; // abre el menú principal
  } else {
    mensaje.style.color = "red";
    mensaje.textContent = "Usuario o contraseña incorrectos";
  }
});
