from django.test import TestCase
from django.urls import reverse

from .models import Stream, Batch, Semester, Student, Subject, Attendance
import datetime


class TestAttendanceFeature(TestCase):
	def setUp(self):
		# create minimal data: program, batch, semester, student, timeslot, routine
		self.stream = Stream.objects.create(name='Test Stream')
		self.batch = Batch.objects.create(stream=self.stream, name='Batch1', code='B1', year=2025)
		# create semesters for batch
		for i in range(1, 3):
			Semester.objects.create(batch=self.batch, number=i)
		self.student = Student.objects.create(stream=self.stream, batch=self.batch, semester=1,
											  student_id='S001', first_name='John', last_name='Doe')
		self.subject = Subject.objects.create(stream=self.stream, batch=self.batch, semester=1,
											  subject_name='Math', subject_code='M101')
		# create and login a staff user
		from django.contrib.auth import get_user_model
		User = get_user_model()
		self.user = User.objects.create_user(username='admin', password='pass')
		self.user.is_staff = True
		self.user.save()
		self.client.force_login(self.user)

	def test_get_attendance_select(self):
		url = reverse('attendance_select')
		response = self.client.get(url, {'batch': self.batch.id, 'semester': 1})
		self.assertEqual(response.status_code, 200)
		self.assertIn('students', response.context)
		self.assertTrue(response.context['students'])
		self.assertIn('subjects', response.context)
		self.assertTrue(response.context['subjects'])

	def test_post_attendance_select(self):
		url = reverse('attendance_select')
		data = {
			'batch': self.batch.id,
			'semester': 1,
			'selected_subjects': [self.subject.id],
			f'student_{self.student.id}': 'Present',
		}
		response = self.client.post(url, data, follow=True)
		self.assertRedirects(response, reverse('unified_dashboard'))
		# attendance record should have been created
		today = datetime.date.today()
		records = Attendance.objects.filter(student=self.student, subject=self.subject, date=today)
		self.assertEqual(records.count(), 1)
		self.assertEqual(records.first().status, 'Present')
