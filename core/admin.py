from django.contrib import admin
from .models import StudentProfile, Skill, ExchangeRequest

@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'department', 'semester')
    list_filter = ('department', 'semester')
    search_fields = ('user__username', 'user__email', 'department')

@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('skill_name', 'skill_type', 'category', 'user', 'created_at')
    list_filter = ('skill_type', 'category', 'created_at')
    search_fields = ('skill_name', 'user__username')
    date_hierarchy = 'created_at'

@admin.register(ExchangeRequest)
class ExchangeRequestAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'requested_skill', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('sender__username', 'receiver__username', 'requested_skill__skill_name')
    date_hierarchy = 'created_at'
    actions = ['mark_rejected']

    @admin.action(description='Reject selected requests')
    def mark_rejected(self, request, queryset):
        queryset.update(status='rejected')  # change to match your status value

# Optional: nicer admin header for the demo
admin.site.site_header = "SkillConnect Admin"
admin.site.site_title = "SkillConnect"
admin.site.index_title = "Manage Users, Skills and Requests"