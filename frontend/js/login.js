
const loginForm = document.getElementById("loginForm");
const message = document.getElementById("message");

loginForm.addEventListener("submit", function(event) {

    event.preventDefault();

    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    if (email === "" || password === "") {
        message.textContent = "Please fill in all fields.";
        message.style.color = "red";
    } else {
        message.textContent = "Login successful! Redirecting...";
message.style.color = "green";

setTimeout(function() {
    window.location.href = "dashboard.html";
}, 1000);
    }

});

const user = {
    name: document.getElementById("name").value,
    email: document.getElementById("email").value,
    role: document.getElementById("role").value,
    faculty: document.getElementById("faculty").value
};

localStorage.setItem("scpsUser", JSON.stringify(user));