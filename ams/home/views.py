from django.views.decorators.http import require_GET, require_POST
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.contrib.auth.views import LoginView
from django.contrib.auth import logout
from django.http import Http404, JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Stream, Student, Batch, Semester, Subject, Attendance
from .forms import BatchForm, ProgramForm, StudentForm
import datetime


# ── Auth views ──────────────────────────────────────────────────────────────

class AdminLoginView(LoginView):
    template_name               = 'home/login.html'
    redirect_authenticated_user = False
    next_page                   = reverse_lazy('unified_dashboard')
    extra_context               = {'role': 'Admin'}

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            logout(request)
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.get_user()
        # Only staff or superusers may access the admin dashboard
        if not (user.is_staff or user.is_superuser):
            form.add_error(None, "You do not have admin privileges.")
            return self.form_invalid(form)
        return super().form_valid(form)


class StudentLoginView(LoginView):
    template_name               = 'home/login.html'
    redirect_authenticated_user = False
    next_page                   = reverse_lazy('student_dashboard')
    extra_context               = {'role': 'Student'}

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            logout(request)
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.get_user()

        # Staff and superusers are not students
        if user.is_staff or user.is_superuser:
            form.add_error(None, "Please use the Admin or Teacher login.")
            return self.form_invalid(form)

        # Try all three ways a student can be linked to a User:
        # 1. Direct FK (user field on Student model)
        # 2. Matching email address
        # 3. Matching student_id to Django username
        student = (
            Student.objects.filter(user=user).first()
            or Student.objects.filter(email=user.email).first()
            or Student.objects.filter(student_id=user.username).first()
        )

        if not student:
            form.add_error(None, "No student account is linked to these credentials.")
            return self.form_invalid(form)

        return super().form_valid(form)


class TeacherLoginView(LoginView):
    template_name               = 'home/login.html'
    redirect_authenticated_user = False
    next_page                   = reverse_lazy('teacher_dashboard')
    extra_context               = {'role': 'Teacher'}

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            logout(request)
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.get_user()
        # Must be staff to be a teacher
        if not user.is_staff:
            form.add_error(None, "You do not have teacher privileges.")
            return self.form_invalid(form)
        # Superusers (admins) should use the Admin login instead
        if user.is_superuser:
            form.add_error(None, "Please use the Admin login.")
            return self.form_invalid(form)
        return super().form_valid(form)


def login_admin(request):
    return AdminLoginView.as_view()(request)


# ── Program / Batch / Student CRUD ──────────────────────────────────────────

@staff_member_required
def add_program(request):
    if request.method == 'POST':
        form = ProgramForm(request.POST)
        if form.is_valid():
            program = form.save()
            messages.success(request, f"Stream '{program.name}' created successfully.")
            return redirect('unified_dashboard')
        else:
            messages.error(request, "Error creating stream. Ensure the code is unique.")
    else:
        form = ProgramForm()
    return render(request, 'home/add_program.html', {'form': form})


@staff_member_required
def add_batch(request):
    if request.method == 'POST':
        form = BatchForm(request.POST)
        if form.is_valid():
            batch = form.save()
            for i in range(1, 9):
                Semester.objects.create(batch=batch, number=i)
            messages.success(request, f"Batch '{batch.name}' created.")
            return redirect('unified_dashboard')
    else:
        form = BatchForm()
    return render(request, 'home/add_batch.html', {'form': form})


@staff_member_required
def add_student(request):
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES)
        if form.is_valid():
            student_id = form.cleaned_data.get('student_id')
            if Student.objects.filter(student_id=student_id).exists():
                messages.error(request, f"Student with ID {student_id} already exists.")
            else:
                form.save()
                messages.success(request, "Student added successfully.")
                return redirect('manage_students')
    else:
        form = StudentForm()
    return render(request, 'home/add_student.html', {
        'form':      form,
        'semesters': range(1, 9),
    })


@staff_member_required
def edit_student(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, f"Student '{student.name}' updated successfully.")
            return redirect('manage_students')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = StudentForm(instance=student)
    return render(request, 'home/edit_student.html', {
        'form':      form,
        'student':   student,
        'semesters': range(1, 9),
    })


@staff_member_required
def delete_student(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        name = student.name
        student.delete()
        messages.success(request, f"Student '{name}' deleted successfully.")
    return redirect('manage_students')


@staff_member_required
def manage_students(request):
    qs = Student.objects.select_related('stream', 'batch').order_by('student_id')

    q = request.GET.get('q', '').strip()
    if q:
        from django.db.models import Q
        qs = qs.filter(
            Q(student_id__icontains=q)         |
            Q(registration_number__icontains=q) |
            Q(first_name__icontains=q)          |
            Q(last_name__icontains=q)           |
            Q(email__icontains=q)               |
            Q(contact_no__icontains=q)          |
            Q(stream__name__icontains=q)        |
            Q(batch__name__icontains=q)
        )

    stream_id = request.GET.get('stream', '')
    if stream_id:
        qs = qs.filter(stream_id=stream_id)

    semester = request.GET.get('semester', '')
    if semester:
        qs = qs.filter(semester=semester)

    streams = Stream.objects.all()
    return render(request, 'home/manage_students.html', {
        'students':          qs,
        'total_count':       Student.objects.count(),
        'filtered_count':    qs.count(),
        'search_query':      q,
        'streams':           streams,
        'selected_stream':   stream_id,
        'selected_semester': semester,
        'semester_range':    range(1, 9),
    })


# ── Dashboards ──────────────────────────────────────────────────────────────

@login_required
def unified_dashboard(request):
    streams         = Stream.objects.all()
    total_students  = Student.objects.count()
    today           = datetime.date.today()
    recent_students = Student.objects.select_related('stream', 'batch').order_by('-id')[:10]
    return render(request, 'home/unified_dashboard.html', {
        'programs':        streams,
        'total_students':  total_students,
        'day_name':        today.strftime('%A'),
        'today_date':      today,
        'recent_students': recent_students,
    })


@staff_member_required
def dashboard(request):
    streams = Stream.objects.all()
    return render(request, 'home/dashboard.html', {'programs': streams})


@require_GET
def get_batches(request):
    stream_id  = request.GET.get('stream_id')
    batches    = Batch.objects.filter(stream_id=stream_id)
    batch_list = []
    for b in batches:
        label         = b.name
        code          = getattr(b, 'code', None)
        start_year    = getattr(b, 'start_year', None)
        end_year      = getattr(b, 'end_year', None)
        year          = getattr(b, 'year', None)
        academic_year = getattr(b, 'academic_year', None)
        if code:
            label += f' ({code})'
        if academic_year:
            label += f' · {academic_year}'
        elif start_year:
            label += f' · {start_year}–{end_year or "present"}'
        elif year:
            label += f' · {year}'
        batch_list.append({'id': b.id, 'name': label})
    return JsonResponse({'batches': batch_list})


def home_page(request):
    return render(request, 'home/index.html')


@login_required
def teacher_dashboard(request):
    # Prevent non-staff users from accessing the teacher dashboard
    if not request.user.is_staff:
        messages.error(request, "You do not have permission to access the teacher dashboard.")
        return redirect('student_dashboard')

    today    = datetime.date.today()
    streams  = Stream.objects.all()
    batches  = Batch.objects.select_related('stream').all()
    subjects = Subject.objects.select_related('stream', 'batch').all()

    today_attendance = Attendance.objects.filter(date=today)
    today_present    = today_attendance.filter(status='Present').count()
    today_absent     = today_attendance.filter(status='Absent').count()
    today_total      = today_present + today_absent
    total_students   = Student.objects.count()

    recent_records = (
        Attendance.objects
        .select_related('student', 'subject')
        .order_by('-date', '-id')[:15]
    )

    batch_stats = [
        {'batch': b, 'count': Student.objects.filter(batch=b).count()}
        for b in batches
    ]

    return render(request, 'home/teacher_dashboard.html', {
        'streams':        streams,
        'batches':        batches,
        'subjects':       subjects,
        'today':          today,
        'today_present':  today_present,
        'today_absent':   today_absent,
        'today_total':    today_total,
        'total_students': total_students,
        'recent_records': recent_records,
        'batch_stats':    batch_stats,
        'day_name':       today.strftime('%A'),
        'today_date':     today,
    })


@login_required
def student_dashboard(request):
    # Prevent staff/admin from accessing the student dashboard
    if request.user.is_staff or request.user.is_superuser:
        messages.error(request, "You do not have permission to access the student dashboard.")
        return redirect('unified_dashboard')

    today   = datetime.date.today()
    student = None

    try:
        student = Student.objects.select_related('stream', 'batch').get(user=request.user)
    except Exception:
        pass
    if not student and request.user.email:
        student = Student.objects.select_related('stream', 'batch').filter(
            email=request.user.email
        ).first()
    if not student:
        student = Student.objects.select_related('stream', 'batch').filter(
            student_id=request.user.username
        ).first()

    subject_stats   = []
    overall_present = 0
    overall_total   = 0

    if student:
        subjects = Subject.objects.filter(
            stream=student.stream,
            batch=student.batch,
            semester=student.semester,
        )
        attendance_qs = Attendance.objects.filter(student=student)

        for subj in subjects:
            subj_att = attendance_qs.filter(subject=subj)
            total    = subj_att.count()
            present  = subj_att.filter(status='Present').count()
            pct      = round((present / total) * 100, 1) if total > 0 else 0.0
            overall_present += present
            overall_total   += total
            subject_stats.append({
                'subject': subj,
                'present': present,
                'absent':  total - present,
                'total':   total,
                'pct':     pct,
            })

        overall_pct       = round((overall_present / overall_total) * 100, 1) if overall_total > 0 else 0.0
        recent_attendance = attendance_qs.select_related('subject').order_by('-date')[:10]
    else:
        subjects          = []
        overall_pct       = 0.0
        recent_attendance = []

    return render(request, 'home/student_dashboard.html', {
        'student':           student,
        'subject_stats':     subject_stats,
        'overall_present':   overall_present,
        'overall_total':     overall_total,
        'overall_pct':       overall_pct,
        'recent_attendance': recent_attendance,
        'today':             today,
    })


# ── Attendance ───────────────────────────────────────────────────────────────

@staff_member_required
def attendance_select(request):
    batches  = Batch.objects.select_related('stream').all().order_by('stream__name', 'code')
    batch_id = request.GET.get('batch')  or request.POST.get('batch')
    sem_val  = request.GET.get('semester') or request.POST.get('semester')
    today    = datetime.date.today()

    selected_batch = Batch.objects.filter(pk=batch_id).select_related('stream').first() if batch_id else None
    semesters      = Semester.objects.filter(batch=selected_batch).order_by('number') if selected_batch else []

    subjects = Subject.objects.filter(batch=selected_batch, semester=sem_val) if (selected_batch and sem_val) else []
    students = Student.objects.filter(batch=selected_batch, semester=sem_val).order_by('student_id') if (selected_batch and sem_val) else []

    existing_status_map        = {}
    already_marked_subject_ids = set()

    if students and subjects:
        today_records = Attendance.objects.filter(
            student__in=students,
            subject__in=subjects,
            date=today,
        ).select_related('student', 'subject')

        for rec in today_records:
            already_marked_subject_ids.add(rec.subject_id)
            existing_status_map.setdefault(rec.student_id, {})[rec.subject_id] = rec.status

    existing_status_map_json = {
        str(sid): {str(subj_id): status for subj_id, status in subj_map.items()}
        for sid, subj_map in existing_status_map.items()
    }

    if request.method == 'POST' and 'selected_subjects' in request.POST:
        selected_subject_ids = request.POST.getlist('selected_subjects')
        from django.db import transaction
        try:
            with transaction.atomic():
                for student in students:
                    status = request.POST.get(f'student_{student.id}')
                    if status:
                        for sid in selected_subject_ids:
                            sub = Subject.objects.get(pk=sid)
                            Attendance.objects.update_or_create(
                                student=student, subject=sub, date=today,
                                defaults={'status': status},
                            )
            messages.success(request, "Attendance saved successfully.")
            return redirect('unified_dashboard')
        except Exception as e:
            messages.error(request, f"Error saving attendance: {e}")

    import json
    return render(request, 'home/attendance_select.html', {
        'batches':                    batches,
        'semesters':                  semesters,
        'selected_batch':             selected_batch,
        'selected_batch_id':          int(batch_id) if batch_id else None,
        'selected_semester_number':   sem_val,
        'manual_routines':            subjects,
        'students':                   students,
        'already_marked_subject_ids': already_marked_subject_ids,
        'existing_status_map_json':   json.dumps(existing_status_map_json),
        'today':                      today,
    })


@login_required
def student_attendance_history(request):
    # Prevent staff/admin from accessing student attendance history
    if request.user.is_staff or request.user.is_superuser:
        messages.error(request, "You do not have permission to access this page.")
        return redirect('unified_dashboard')

    from collections import defaultdict, OrderedDict
    today   = datetime.date.today()
    student = None

    try:
        student = Student.objects.select_related('stream', 'batch').get(user=request.user)
    except Exception:
        pass
    if not student and request.user.email:
        student = Student.objects.select_related('stream', 'batch').filter(
            email=request.user.email
        ).first()
    if not student:
        student = Student.objects.select_related('stream', 'batch').filter(
            student_id=request.user.username
        ).first()

    if not student:
        return render(request, 'home/student_attendance_history.html', {'student': None})

    subjects = Subject.objects.filter(
        stream=student.stream,
        batch=student.batch,
        semester=student.semester,
    )

    qs = (
        Attendance.objects
        .filter(student=student)
        .select_related('subject')
        .order_by('-date', 'subject__subject_name')
    )

    selected_subject = request.GET.get('subject', '')
    selected_status  = request.GET.get('status', '')
    selected_month   = request.GET.get('month', '')

    if selected_subject:
        qs = qs.filter(subject_id=selected_subject)
    if selected_status in ('Present', 'Absent'):
        qs = qs.filter(status=selected_status)
    if selected_month:
        try:
            year, month = selected_month.split('-')
            qs = qs.filter(date__year=int(year), date__month=int(month))
        except (ValueError, AttributeError):
            pass

    grouped_raw = defaultdict(list)
    for rec in qs:
        grouped_raw[rec.date].append(rec)
    grouped_by_date = OrderedDict(
        sorted(grouped_raw.items(), key=lambda x: x[0], reverse=True)
    )

    all_records   = Attendance.objects.filter(student=student)
    total         = all_records.count()
    total_present = all_records.filter(status='Present').count()
    total_absent  = total - total_present
    overall_pct   = round((total_present / total) * 100, 1) if total > 0 else 0.0
    available_months = [d.strftime('%Y-%m') for d in all_records.dates('date', 'month', order='DESC')]

    return render(request, 'home/student_attendance_history.html', {
        'student':          student,
        'subjects':         subjects,
        'grouped_by_date':  grouped_by_date,
        'filtered_count':   qs.count(),
        'total':            total,
        'total_present':    total_present,
        'total_absent':     total_absent,
        'overall_pct':      overall_pct,
        'available_months': available_months,
        'selected_subject': selected_subject,
        'selected_status':  selected_status,
        'selected_month':   selected_month,
        'today':            today,
    })


# ── Program detail — FULL stream overview ────────────────────────────────────

@staff_member_required
def program_detail(request, code):
    stream   = get_object_or_404(Stream, code=code)
    batches  = Batch.objects.filter(stream=stream).order_by('year', 'name')
    students = Student.objects.filter(stream=stream).select_related('batch').order_by('student_id')
    subjects = Subject.objects.filter(stream=stream).order_by('semester', 'subject_name')

    # Per-batch breakdown
    batch_data = []
    for batch in batches:
        b_students = students.filter(batch=batch)
        b_subjects = subjects.filter(batch=batch)
        batch_data.append({
            'batch':         batch,
            'student_count': b_students.count(),
            'subject_count': b_subjects.count(),
            'students':      b_students,
            'subjects':      b_subjects,
        })

    semester_list = sorted(set(subjects.values_list('semester', flat=True)))

    return render(request, 'home/program.html', {
        'stream':          stream,
        'program':         stream,
        'code':            code,
        'batches':         batches,
        'batch_data':      batch_data,
        'students':        students,
        'subjects':        subjects,
        'semester_list':   semester_list,
        'total_students':  students.count(),
        'total_subjects':  subjects.count(),
        'total_batches':   batches.count(),
        'semesters_range': range(1, 9),
    })


@staff_member_required
def program_semesters(request, code):
    stream = get_object_or_404(Stream, code=code)
    if request.method != 'POST':
        return redirect('program', code=code)
    semesters = request.POST.getlist('semesters')
    valid     = [int(s) for s in semesters if s.isdigit() and 1 <= int(s) <= 8]
    items     = [{'semester': s, 'manage_url': reverse('program_semester_manage', args=[code, s])} for s in sorted(valid)]
    return render(request, 'home/semester_list.html', {
        'program_code': code, 'program_title': stream.name, 'semesters': items
    })


@staff_member_required
def program_semester_manage(request, code, sem):
    stream = get_object_or_404(Stream, code=code)
    return render(request, 'home/semester_manage.html', {
        'program_code': code, 'program_title': stream.name, 'semester': sem
    })


@staff_member_required
def program_semester_students(request, code, sem):
    stream   = get_object_or_404(Stream, code=code)
    students = Student.objects.filter(stream=stream, semester=sem).order_by('student_id')
    return render(request, 'home/semester_students.html', {
        'program_code': code, 'program_title': stream.name,
        'semester': sem, 'students': students,
    })


# ── Export ───────────────────────────────────────────────────────────────────

@staff_member_required
def export_attendance(request):
    streams      = Stream.objects.all()
    stream_id    = request.GET.get("stream")
    batch_id     = request.GET.get("batch")
    semester_num = request.GET.get("semester")
    section      = request.GET.get("section")
    start_date   = request.GET.get("start_date")
    end_date     = request.GET.get("end_date")

    batches  = Batch.objects.filter(stream_id=stream_id) if stream_id else Batch.objects.all()
    subjects = Subject.objects.none()
    students = Student.objects.none()
    table_data           = []
    total_operating_days = 0
    selected_stream      = Stream.objects.filter(id=stream_id).first() if stream_id else None
    selected_batch       = Batch.objects.filter(id=batch_id).first()   if batch_id  else None

    if all([stream_id, batch_id, semester_num, start_date, end_date]):
        student_filter = {'stream_id': stream_id, 'batch_id': batch_id, 'semester': semester_num}
        if section:
            student_filter['section'] = section
        students      = Student.objects.filter(**student_filter).order_by('student_id')
        subjects      = Subject.objects.filter(stream_id=stream_id, batch_id=batch_id, semester=semester_num)
        attendance_qs = Attendance.objects.filter(subject__in=subjects, date__range=[start_date, end_date])
        total_operating_days = attendance_qs.values('date').distinct().count()

        for sn, student in enumerate(students, start=1):
            subject_attendance = []
            for subj in subjects:
                subj_qs         = attendance_qs.filter(subject=subj, student=student)
                total_subj_days = attendance_qs.filter(subject=subj).values('date').distinct().count()
                present_count   = subj_qs.filter(status="Present").count()
                absent_count    = subj_qs.filter(status="Absent").count()
                pct = round((present_count / total_subj_days) * 100, 1) if total_subj_days > 0 else 0.0
                subject_attendance.append({
                    'present': present_count, 'absent': absent_count,
                    'total': total_subj_days, 'pct': pct,
                })
            present_days = attendance_qs.filter(student=student, status="Present").values('date').distinct().count()
            absent_days  = total_operating_days - present_days
            present_pct  = round((present_days / total_operating_days) * 100, 1) if total_operating_days > 0 else 0.0
            absent_pct   = round((absent_days  / total_operating_days) * 100, 1) if total_operating_days > 0 else 0.0
            table_data.append({
                'sn': sn, 'name': student.name, 'roll': getattr(student, 'student_id', 'N/A'),
                'contact_no': getattr(student, 'contact_no', 'N/A'),
                'subject_attendance': subject_attendance,
                'present': present_days, 'absent': absent_days,
                'present_pct': present_pct, 'absent_pct': absent_pct,
            })

    return render(request, "home/export_attendance.html", {
        "streams": streams, "batches": batches, "subjects": subjects,
        "table_data": table_data, "filters": request.GET,
        "selected_stream": selected_stream, "selected_batch": selected_batch,
        "semester_num": semester_num, "section": section,
        "start_date": start_date, "end_date": end_date,
        "total_operating_days": total_operating_days,
    })


@staff_member_required
def add_subject(request):
    if request.method == 'POST':
        batch_id = request.POST.get('batch')
        semester = request.POST.get('semester')
        code     = request.POST.get('subject_code')
        name     = request.POST.get('subject_name')

        if not all([batch_id, semester, code, name]):
            messages.error(request, "All fields are required.")
            return redirect('add_subject')

        try:
            batch_obj = get_object_or_404(Batch, pk=batch_id)
            Subject.objects.create(
                stream=batch_obj.stream,
                batch=batch_obj,
                semester=semester,
                subject_code=code,
                subject_name=name,
            )
            messages.success(request, f"Subject '{name}' added successfully!")
            return redirect('unified_dashboard')
        except Exception as e:
            messages.error(request, f"Error: {e}")
            return redirect('add_subject')

    return render(request, 'home/add_subject.html', {
        'programs': Stream.objects.all(),
      
        'batches':  Batch.objects.select_related('stream').all(),
    })