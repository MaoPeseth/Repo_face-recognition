// Sample user database (in real application, this would come from backend)
const sampleUsers = [
  {
    id: 1,
    phoneNumber: "0123456789",
    password: "lecturer123",
    role: "lecturer",
    name: "John Doe",
    email: "john@example.com",
  },
  {
    id: 2,
    phoneNumber: "0987654321",
    password: "header123",
    role: "header",
    name: "Jane Smith",
    email: "jane@example.com",
  },
  {
    id: 3,
    phoneNumber: "0555555555",
    password: "lecturer456",
    role: "lecturer",
    name: "Mike Johnson",
    email: "mike@example.com",
  },
];

// Initialize sample users in localStorage (for demo purposes)
function initializeSampleUsers() {
  if (!localStorage.getItem("users")) {
    localStorage.setItem("users", JSON.stringify(sampleUsers));
  }
}

// Get all users from localStorage
function getUsers() {
  const usersData = localStorage.getItem("users");
  return usersData ? JSON.parse(usersData) : [];
}

// Save user session
function saveUserSession(user) {
  const sessionData = {
    id: user.id,
    phoneNumber: user.phoneNumber,
    role: user.role,
    name: user.name,
    email: user.email,
    loginTime: new Date().toISOString(),
  };
  localStorage.setItem("currentUser", JSON.stringify(sessionData));
}

// Get current user session
function getCurrentUser() {
  const userData = localStorage.getItem("currentUser");
  return userData ? JSON.parse(userData) : null;
}

// Remove user session (logout)
function logout() {
  // Call backend logout endpoint
  fetch("/api/logout", {
    method: "POST",
    credentials: "include", // Include cookies
  })
    .then(() => {
      localStorage.removeItem("currentUser");
      window.location.href = "index.html"; // Redirect to login page
    })
    .catch(() => {
      // Even if backend call fails, clear local session
      localStorage.removeItem("currentUser");
      window.location.href = "index.html";
    });
}

// Verify login credentials
function verifyLogin(phoneNumber, password, role) {
  const users = getUsers();
  const user = users.find(
    (u) => u.phoneNumber === phoneNumber && u.password === password,
  );

  if (!user) {
    return {
      success: false,
      message: "Invalid phone number or password",
    };
  }

  if (role && user.role !== role) {
    return {
      success: false,
      message: `You are not registered as a ${role}. You are a ${user.role}.`,
    };
  }

  return {
    success: true,
    user: user,
  };
}

// DOM Elements
const loginForm = document.getElementById("loginForm");
const phoneNumberInput = document.getElementById("phoneNumber");
const passwordInput = document.getElementById("password");
const rememberMeCheckbox = document.querySelector(".rectangle-4");
const errorMessage = document.getElementById("errorMessage");
const forgotPasswordLink = document.getElementById("forgotPasswordLink");
const roleBtns = document.querySelectorAll(".role-btn");

let selectedRole = null;

// Event Listeners
document.addEventListener("DOMContentLoaded", function () {
  // Check backend for active session
  fetch("/api/current_user", {
    method: "GET",
    credentials: "include", // Include cookies
  })
    .then((res) => res.json())
    .then((data) => {
      if (data && data.phoneNumber) {
        // User is already logged in on backend
        // Save to localStorage for consistency
        saveUserSession(data);
        redirectToDashboard(data.role || "lecturer");
      } else {
        // Not logged in, show login form
        setupEventListeners();
      }
    })
    .catch(() => {
      // Error checking session, show login form
      setupEventListeners();
    });
});

function setupEventListeners() {
  // Role selection
  roleBtns.forEach((btn) => {
    btn.addEventListener("click", function () {
      roleBtns.forEach((b) => b.classList.remove("active"));
      this.classList.add("active");
      selectedRole = this.getAttribute("data-role");
    });
  });

  // Remember me checkbox
  rememberMeCheckbox.addEventListener("click", function () {
    this.classList.toggle("checked");
  });

  // Form submission
  loginForm.addEventListener("submit", function (e) {
    e.preventDefault();
    handleLogin();
  });

  // Forgot password
  forgotPasswordLink.addEventListener("click", function (e) {
    e.preventDefault();
    showForgotPasswordDialog();
  });

  // Clear error message when user types
  phoneNumberInput.addEventListener("input", clearError);
  passwordInput.addEventListener("input", clearError);
}

function handleLogin() {
  const phoneNumber = phoneNumberInput.value.trim();
  const password = passwordInput.value.trim();

  // Validation
  if (!phoneNumber || !password) {
    showError("Please enter both phone number and password");
    return;
  }

  if (phoneNumber.length < 9) {
    showError("Please enter a valid phone number");
    return;
  }

  if (password.length < 5) {
    showError("Password must be at least 5 characters");
    return;
  }

  // Call backend API instead of local verification
  fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include", // CRITICAL: Send cookies with request
    body: JSON.stringify({
      phoneNumber: phoneNumber,
      password: password,
      role: selectedRole,
    }),
  })
    .then((res) => res.json())
    .then((data) => {
      if (!data.success) {
        showError(data.message || "Login failed");
        return;
      }

      // Save session locally with data from backend
      saveUserSession({
        id: data.user.id || 1,
        phoneNumber: data.user.phoneNumber || phoneNumber,
        role: data.user.role || selectedRole || "lecturer",
        name: data.user.name || "User",
        email: data.user.email || "",
      });

      // Save "remember me" preference
      if (rememberMeCheckbox.classList.contains("checked")) {
        localStorage.setItem(
          "rememberMe",
          JSON.stringify({
            phoneNumber: data.user.phoneNumber || phoneNumber,
            role: data.user.role || selectedRole,
          }),
        );
      }

      // Redirect to dashboard
      redirectToDashboard(data.user.role || selectedRole || "lecturer");
    })
    .catch((err) => {
      showError(`Login error: ${err.message}`);
    });
}

function showError(message) {
  errorMessage.textContent = message;
  errorMessage.classList.add("show");
}

function clearError() {
  errorMessage.classList.remove("show");
  errorMessage.textContent = "";
}

function redirectToDashboard(role) {
  // Simulate redirection
  window.location.href = `dashboard.html?role=${role}`;
}

function showForgotPasswordDialog() {
  const newPassword = prompt("Enter your phone number to reset password:", "");
  if (newPassword === null) return;

  const users = getUsers();
  const user = users.find((u) => u.phoneNumber === newPassword);

  if (!user) {
    alert("Phone number not found in system");
    return;
  }

  alert(
    `Dear ${user.name},\n\nYour temporary password is: ${user.password}\n\nPlease change it after logging in.`,
  );
}

// Demo: Display available test credentials on page load
function displayTestCredentials() {
  console.log("=== TEST CREDENTIALS ===");
  sampleUsers.forEach((user) => {
    console.log(
      `Role: ${user.role}, Phone: ${user.phoneNumber}, Password: ${user.password}`,
    );
  });
  console.log("========================");
}

displayTestCredentials();
