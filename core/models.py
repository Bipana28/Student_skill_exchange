from django.db import models
from django.contrib.auth.models import User
from django.conf import settings


class StudentProfile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )

    
    department = models.CharField(
    max_length=100,
    blank=True
)

    semester = models.CharField(
    max_length=30,
    blank=True
)

    phone = models.CharField(
        max_length=15,
        blank=True, default=''
)
    bio = models.TextField(
        blank=True
 )

    def __str__(self):
        return self.user.username

class Skill(models.Model):

    SKILL_TYPE = [
        ('OFFER', 'Can Teach'),
        ('WANT', 'Want to Learn'),
    ]

    CATEGORY_CHOICES = [
        ('Programming', 'Programming'),
        ('Graphic Design', 'Graphic Design'),
        ('Communication', 'Communication'),
        ('Photography', 'Photography'),
        ('Video Editing', 'Video Editing'),
        ('Microsoft Office', 'Microsoft Office'),
        ('Language Learning', 'Language Learning'),
        ('Other', 'Other'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='skills'
    )

    skill_name = models.CharField(max_length=100)

    skill_type = models.CharField(
        max_length=10,
        choices=SKILL_TYPE
    )

    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES
    )

    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.skill_name} - {self.skill_type}"
    
class ExchangeRequest(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('REJECTED', 'Rejected'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'), 
    ]

    sender = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='sent_requests'
    )
    receiver = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='received_requests'
    )
    requested_skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name='requests_received'
    )
    offered_skill = models.ForeignKey(
        Skill, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='requests_offered'
    )
    message = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    
    time_confirmed = models.BooleanField(default=False)
    slot1 = models.DateTimeField(null=True, blank=True)
    slot2 = models.DateTimeField(null=True, blank=True)
    slot3 = models.DateTimeField(null=True, blank=True)
    meet_link = models.URLField(blank=True)

    receiver_done = models.BooleanField(default=False)
    sender_done = models.BooleanField(default=False)
class Review(models.Model):
    exchange = models.ForeignKey(ExchangeRequest, on_delete=models.CASCADE)
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_given')
    reviewee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_received')
    rating = models.PositiveSmallIntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('exchange', 'reviewer')

    @property
    def slots(self):
        return [s for s in (self.slot1, self.slot2, self.slot3) if s]
    
    def __str__(self):
        return f"{self.sender.username} -> {self.receiver.username} ({self.status})"    
    