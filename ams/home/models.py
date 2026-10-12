from django.db import models
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

User = get_user_model()


class Profile(models.Model):
    USER_TYPE_CHOICES = (
        ('student', 'Student'),
        ('teacher', 'Teacher'),
        ('admin',   'Admin'),
    )
    user      = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES, default='student')
    photo     = models.ImageField(upload_to='profile_photos/', blank=True, null=True)

    def __str__(self):
        return f"Profile for {self.user.username} ({self.get_user_type_display()})"


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    Profile.objects.get_or_create(user=instance)


class Stream(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, unique=True, default="BIT")

    class Meta:
        verbose_name        = 'Stream'
        verbose_name_plural = 'Streams'

    def __str__(self):
        return f"{self.name} ({self.code})"


class Teacher(models.Model):
    user          = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile')
    employee_id   = models.CharField(max_length=50, unique=True)
    first_name    = models.CharField(max_length=100)
    last_name     = models.CharField(max_length=100)
    email         = models.EmailField(blank=True)
    contact_no    = models.CharField(max_length=15, blank=True)
    department    = models.CharField(max_length=100, blank=True)
    qualification = models.CharField(max_length=200, blank=True)
    date_joined   = models.DateField(auto_now_add=True)

    class Meta:
        ordering = ('employee_id',)

    def __str__(self):
        return f"{self.employee_id} - {self.first_name} {self.last_name}"

    @property
    def name(self):
        return f"{self.first_name} {self.last_name}"


class Batch(models.Model):
    stream       = models.ForeignKey(Stream, on_delete=models.CASCADE, related_name='batches', null=True, blank=True)
    year         = models.IntegerField(default=2024)
    name         = models.CharField(max_length=200, help_text="e.g., Morning Section A")
    code         = models.CharField(max_length=50, unique=True, help_text="e.g., BATCH-2024-01")
    date_created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        stream_name = self.stream.name if self.stream else "No Stream"
        return f"{stream_name} | {self.name} ({self.year})"

    class Meta:
        verbose_name        = 'Batch'
        verbose_name_plural = 'Batches'


class Semester(models.Model):
    batch  = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='semesters')
    number = models.PositiveSmallIntegerField()

    def __str__(self):
        return f"{self.batch} - Semester {self.number}"

    class Meta:
        unique_together = ('batch', 'number')
        ordering        = ['number']


class Student(models.Model):
    stream              = models.ForeignKey(Stream, on_delete=models.CASCADE, related_name='students')
    batch               = models.ForeignKey(Batch,  on_delete=models.CASCADE, related_name='students', null=True, blank=True)
    semester            = models.IntegerField()
    student_id          = models.CharField(max_length=50, unique=True)
    # ── NEW FIELDS ──────────────────────────────────────────────────────────
    registration_number = models.CharField(
        max_length=50, unique=True, null=True, blank=True,
        help_text='Official university registration number',
    )
    dob                 = models.DateField(null=True, blank=True, verbose_name='Date of Birth')
    # ────────────────────────────────────────────────────────────────────────
    first_name          = models.CharField(max_length=100)
    last_name           = models.CharField(max_length=100)
    email               = models.EmailField(blank=True)
    contact_no          = models.CharField(max_length=15, blank=True)
    section             = models.CharField(max_length=10, default='A')
    photo               = models.ImageField(upload_to='students/photos/', blank=True, null=True)
    date_joined         = models.DateField(auto_now_add=True)

    # link to auth user (optional — set by admin when creating login)
    user = models.OneToOneField(
        User, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='student_profile',
    )

    class Meta:
        ordering = ('student_id',)

    def __str__(self):
        return f"{self.student_id} - {self.first_name} {self.last_name}"

    @property
    def name(self):
        return f"{self.first_name} {self.last_name}"


class Subject(models.Model):
    stream       = models.ForeignKey(Stream, on_delete=models.CASCADE)
    batch        = models.ForeignKey(Batch,  on_delete=models.CASCADE)
    semester     = models.IntegerField()
    subject_code = models.CharField(max_length=20)
    subject_name = models.CharField(max_length=100)

    class Meta:
        ordering = ('stream', 'semester', 'subject_name')

    def __str__(self):
        return f"{self.subject_code} - {self.subject_name} ({self.batch})"


class Attendance(models.Model):
    STATUS_CHOICES = (('Present', 'Present'), ('Absent', 'Absent'), ('Excused', 'Excused'))
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendance_records')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='attendance_records')
    date    = models.DateField()
    status  = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Present')

    class Meta:
        unique_together     = ('student', 'subject', 'date')
        verbose_name        = 'Attendance Record'
        verbose_name_plural = 'Attendance Records'

    def __str__(self):
        return f"{self.student} - {self.subject} on {self.date} ({self.status})"
    
    