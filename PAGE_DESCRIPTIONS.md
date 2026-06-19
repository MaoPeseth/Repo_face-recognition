# Page Descriptions — FaceTrack Web Application

---

## 3.5.6 Lecturer Management Page

The lecturer management page provides a searchable, role-filtered directory of all system users — lecturers and department heads — and is accessible only to accounts holding the `header` role. On load, the page calls `/api/me` to verify both authentication and role; any non-header account is redirected to the dashboard immediately. The page then fetches all users from `/api/users` and renders them in a table showing the profile photo, full name, email address, phone number, role badge, and account creation date.

A search input filters the table in real time against name, email, and phone number. Three role-filter tabs — All, Lecturers, and Dept. Head — narrow the list by the `role` field stored in PostgreSQL. Each row carries two action buttons: an edit button and a delete button.

The **Add Lecturer** button in the top-right corner opens an inline modal form. The form collects full name, phone number, email, role (Lecturer or Department Head), password, and an optional profile photo. Submitting the form posts to `/api/auth/register`, which creates a new hashed-password account in PostgreSQL. The edit button opens the same modal pre-filled with the selected user's data and patches the record via `PUT /api/users/{id}`; the password field is optional on edit and is left blank to preserve the existing credential. Uploading a new photo replaces the stored picture. The delete button opens a confirmation modal and, on confirm, calls `DELETE /api/users/{id}` to remove the account permanently. All outcomes — success or failure — surface as a toast notification.

---

## 3.5.7 Attendance Analytics Page

The attendance analytics page gives lecturers an aggregate view of student attendance performance for a chosen class and time period. The page is open to all authenticated users. On load it defaults the date range to the current calendar month; quick-range buttons let the user switch instantly to **This Week**, **This Month**, or **Semester** (January–June or July–December based on the current month).

Year and section are selected through pill buttons at the top. After choosing a class and pressing **Apply**, the page fetches `/api/attendance/analytics?year=…&section=…&date_start=…&date_end=…`, which returns one summary row per student covering the count of Present, Late, Absent, and Permission days, the overall attendance rate as a percentage, the current consecutive-absent streak, and a pre-computed warning level.

Four summary cards at the top of the results show the total student count, the number in **Good Standing** (≥ 80 %), the number flagged as **Need Attention** (70–79 %), and the number at **Critical Risk** (< 70 %). Below the cards, a sortable table lists every student with a colour-coded attendance-rate bar (green / yellow / red), a streak column that highlights in red when three or more consecutive absences are detected, and a status badge that pulses for Warning and Critical entries. Three filter tabs — All, Warning, and Critical — reduce the table to only the relevant risk tier. A live search box filters by student name in either English or Khmer, or by student identifier. Column headers are clickable to sort ascending or descending by any field.

---

## 3.5.8 Extra and Override Classes Page

The extra and override classes page allows a lecturer to book one-off sessions outside the regular timetable, such as make-up classes, extra tutorials, or room swaps. A date picker at the top sets the working date and displays the corresponding day of the week.

The page is divided into two panels. The left panel shows the existing regular schedule for that weekday as a read-only reference, helping the lecturer identify free slots before booking. The right panel contains a form to create a new extra session by selecting a room, start and end time, and optionally a subject, year, section, and a short note. Submitting the form posts to `/api/extra-sessions` and the booking is saved in PostgreSQL; the edge server picks it up alongside the regular schedule so face recognition attendance applies to the extra session as normal. Below the form, all sessions already booked for the selected date are listed, each with a **Remove** button to cancel the booking.
