from django.urls import path
from . import views
from django.contrib.auth.views import LogoutView

urlpatterns = [
    # Home
    path('', views.home_page, name='home'),

    # Dashboards
    path('dashboard/',         views.dashboard,         name='dashboard'),
    path('unified-dashboard/', views.unified_dashboard, name='unified_dashboard'),
    path('student-dashboard/', views.student_dashboard, name='student_dashboard'),
    path('teacher-dashboard/', views.teacher_dashboard, name='teacher_dashboard'),

    # Registration / Adding Data
    path('add-stream/',  views.add_program, name='add_program'),
    path('add-batch/',   views.add_batch,   name='add_batch'),
    path('add-student/', views.add_student, name='add_student'),
    path('add-subject/', views.add_subject, name='add_subject'),

    # Student Management (edit + delete)
    path('manage/students/',              views.manage_students, name='manage_students'),
    path('manage/students/<int:pk>/edit/', views.edit_student,   name='edit_student'),
    path('manage/students/<int:pk>/delete/', views.delete_student, name='delete_student'),

    # Attendance & History
    path('attendance/',    views.attendance_select,          name='attendance_select'),
    path('my-attendance/', views.student_attendance_history, name='student_attendance_history'),

    # Authentication
    path('login/admin/',   views.login_admin,                name='login_admin'),
    path('login/student/', views.StudentLoginView.as_view(), name='login_student'),
    path('login/teacher/', views.TeacherLoginView.as_view(), name='login_teacher'),
    path('logout/',        LogoutView.as_view(next_page='home'), name='logout'),

    # Program & Semester
    path('program/<slug:code>/',
         views.program_detail, name='program'),
    path('program/<slug:code>/semesters/',
         views.program_semesters, name='program_semesters'),
    path('program/<slug:code>/semester/<int:sem>/manage/',
         views.program_semester_manage, name='program_semester_manage'),
    path('program/<slug:code>/semester/<int:sem>/students/',
         views.program_semester_students, name='program_semester_students'),

    # Export
    path('export-records/', views.export_attendance, name='export_records'),

    # AJAX
    path('ajax/get_batches/', views.get_batches, name='get_batches'),
]