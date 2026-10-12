from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as DefaultUserAdmin
from django.utils.html import format_html

from .models import Profile, Student, Batch, Stream, Semester, Teacher
from .models import Subject, Attendance

User = get_user_model()


class ProfileInline(admin.StackedInline):
	model = Profile
	can_delete = False
	verbose_name_plural = 'Profile'
	fk_name = 'user'
	readonly_fields = ('photo_preview',)

	def photo_preview(self, instance):
		if instance.photo:
			return format_html('<img src="{}" style="max-height: 150px;"/>', instance.photo.url)
		return "No photo"


class UserAdmin(DefaultUserAdmin):
	inlines = (ProfileInline,)


# Unregister and re-register User with the inline
from django.contrib.auth.models import User as DjangoUser
admin.site.unregister(DjangoUser)
admin.site.register(DjangoUser, UserAdmin)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
	list_display = ('user', 'user_type', 'photo_preview')
	list_filter = ('user_type',)
	readonly_fields = ('photo_preview',)

	def photo_preview(self, instance):
		if instance.photo:
			return format_html('<img src="{}" style="max-height: 150px;"/>', instance.photo.url)
		return "No photo"
	photo_preview.short_description = 'Photo Preview'






@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
	list_display = ('stream', 'batch', 'semester', 'subject_name', 'subject_code')
	list_filter = ('stream', 'batch', 'semester')
	search_fields = ('subject_name', 'subject_code')


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
	list_display = ('student', 'subject', 'date', 'status')
	list_filter = ('date', 'status')
	search_fields = ('student__student_id', 'student__first_name', 'student__last_name', 'subject__subject_name')



@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
	list_display = ('student_id', 'first_name', 'last_name', 'section', 'contact_no', 'email', 'stream', 'batch', 'semester')
	list_filter = ('section', 'stream', 'batch', 'semester')
	search_fields = ('student_id', 'first_name', 'last_name', 'email', 'contact_no')
	ordering = ('student_id',)
	readonly_fields = ('photo_preview',)

	fieldsets = (
		(None, {'fields': ('stream', 'batch', 'semester', 'section', 'student_id', 'first_name', 'last_name', 'email', 'contact_no')}),
		('Photo', {'fields': ('photo', 'photo_preview')}),
	)

	def photo_preview(self, instance):
		if instance.photo:
			return format_html('<img src="{}" style="max-height: 120px;"/>', instance.photo.url)
		return 'No photo'


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
	list_display = ('employee_id', 'first_name', 'last_name', 'department', 'contact_no', 'email')
	list_filter = ('department',)
	search_fields = ('employee_id', 'first_name', 'last_name', 'email', 'contact_no', 'department')
	ordering = ('employee_id',)

	fieldsets = (
		(None, {'fields': ('user', 'employee_id', 'first_name', 'last_name', 'email', 'contact_no')}),
		('Professional', {'fields': ('department', 'qualification')}),
		('Metadata', {'fields': ('date_joined',), 'classes': ('collapse',)}),
	)


# Add a simple admin view that redirects the logged-in user to their own User change page
from django.urls import path
from django.shortcuts import redirect


def my_profile_view(request):
	if not request.user.is_authenticated:
		return redirect('admin:login')
	return redirect('admin:auth_user_change', request.user.pk)


# Insert the view into admin URLs
original_get_urls = admin.site.get_urls


def get_urls():
	urls = [
		path('my-profile/', admin.site.admin_view(my_profile_view), name='my_profile'),
	]
	return urls + original_get_urls()


admin.site.get_urls = get_urls
