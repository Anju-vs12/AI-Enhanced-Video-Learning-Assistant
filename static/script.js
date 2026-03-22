// Sign Up Logic
const signupForm = document.getElementById('signupForm');
if (signupForm) {
    signupForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const fields = {
            fname: document.getElementById('fname').value,
            lname: document.getElementById('lname').value,
            email: document.getElementById('email').value,
            phone: document.getElementById('phone').value,
            username: document.getElementById('username').value,
            password: document.getElementById('password').value,
            confirm: document.getElementById('confirm_password').value
        };

        // Validation
        if (Object.values(fields).some(val => val === "")) {
            alert("Please fill in all fields!");
            return;
        }
        if (fields.password !== fields.confirm) {
            alert("Passwords do not match!");
            return;
        }

        const response = await fetch('/api/signup', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(fields)
        });

        if (response.ok) {
            alert("Registration successful!");
            window.location.href = '/';
        } else {
            const err = await response.json();
            alert(err.message);
        }
    });
}

// Login Logic
const loginForm = document.getElementById('loginForm');
if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('login_user').value;
        const password = document.getElementById('login_pass').value;

        const response = await fetch('/api/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, password})
        });

        if (response.ok) {
            window.location.href = '/dashboard';
        } else {
            alert("Invalid Credentials!");
        }
    });
}