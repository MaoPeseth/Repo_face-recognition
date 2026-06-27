# Face Recognition Attendance System - Login Guide

## ✅ Login System Features

This login system includes:

- ✓ Real form validation
- ✓ User authentication
- ✓ Role-based access (Lecturer/Header)
- ✓ Session management
- ✓ Remember me functionality
- ✓ Dashboard after login
- ✓ Logout functionality
- ✓ Error handling

## 🔐 Test Credentials

Use these credentials to test the login system:

### Lecturer Accounts

| Phone Number | Password    | Role     |
| ------------ | ----------- | -------- |
| 0123456789   | lecturer123 | Lecturer |
| 0555555555   | lecturer456 | Lecturer |

### Department Head Account

| Phone Number | Password  | Role   |
| ------------ | --------- | ------ |
| 0987654321   | header123 | Header |

## 📋 How to Use

### 1. **Login Page (index.html)**

- Enter your **phone number**
- Enter your **password**
- Select your **role** (Lecturer or Header)
- Check "Remember me" if desired
- Click "SIGN IN"

### 2. **Role Selection**

- Click on **Lecturer** or **Header** role button to select your role
- The selected role button will highlight with the gold color
- This is required for role-based validation

### 3. **Features**

- **Forgot Password?** - Shows temporary password for your account
- **Remember Me** - Saves your preference (optional)
- **Error Messages** - Clear error feedback for invalid entries

### 4. **Dashboard (dashboard.html)**

After successful login, you'll be redirected to the dashboard where you can:

- View your user information
- Access Attendance System
- View Reports
- Access Settings
- Edit Profile
- Logout

## 🔧 Technical Details

### Files Included:

1. **index.html** - Login page with form inputs
2. **dashboard.html** - Main dashboard after login
3. **script.js** - Authentication logic and user management
4. **style.css** - Login page specific styles
5. **globals.css** - Global styles and reset
6. **README.md** - This documentation file

### Storage:

- User data is stored in browser's **localStorage**
- Session data persists until logout
- No backend database required for demo

### Validation:

- Phone number: Required (minimum 9 characters)
- Password: Required (minimum 5 characters)
- Role: Must be selected before login
- Credentials are verified against user database

## 🚀 How to Run

1. **Open in Browser:**

   ```
   Open index.html in your web browser
   ```

2. **Enter Test Credentials:**

   ```
   Phone: 0123456789
   Password: lecturer123
   Role: Select "Lecturer"
   Click "SIGN IN"
   ```

3. **View Dashboard:**

   ```
   You'll be redirected to dashboard.html
   View your user info and available features
   ```

4. **Logout:**
   ```
   Click "Logout" button to return to login page
   Session will be cleared
   ```

## 🔒 Security Notes

**This is a demo system. In production:**

- ✓ Use HTTPS instead of HTTP
- ✓ Never store passwords in localStorage
- ✓ Implement backend authentication (Node.js, Python, etc.)
- ✓ Use secure session tokens (JWT)
- ✓ Hash passwords with bcrypt or similar
- ✓ Implement rate limiting for login attempts
- ✓ Add 2FA (Two-Factor Authentication)
- ✓ Use secure database for user storage

## 📚 Next Steps

### To add more features:

1. **Create Attendance Page:**
   - Connect to camera/face recognition
   - Record attendance with timestamps
   - Display attendance records

2. **Create Reports Page:**
   - Show attendance statistics
   - Generate PDF reports
   - Filter by date/class/student

3. **Create Settings Page:**
   - Change password
   - Update profile
   - Configure notifications

4. **Backend Integration:**
   - Setup Node.js/Python server
   - Create API endpoints
   - Connect to real database (MySQL, MongoDB)
   - Implement face recognition

## 🐛 Troubleshooting

### Login not working?

- Check console for errors (F12)
- Verify phone number and password match test credentials
- Make sure role is selected
- Clear browser cache if needed

### Session lost?

- Session is stored in localStorage
- Works only in current browser
- Will be cleared on browser data clear

### Dashboard not loading?

- Check if currentUser exists in localStorage
- Verify redirect parameters are correct
- Check browser console for errors

## 📞 Support

For questions or issues, refer to:

- Browser Console (F12) for error messages
- Test credentials listed above
- Check validation error messages on login page

---

**Created:** 2026
**Last Updated:** March 5, 2026
**Status:** ✅ Fully Functional
