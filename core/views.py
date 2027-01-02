from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import (
    get_user_model,
    login as auth_login,
    authenticate,
    logout as auth_logout
)
from .models import StudentProfile, Skill, ExchangeRequest
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.db import IntegrityError, transaction
import re
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib.admin.views.decorators import staff_member_required
from django.core.mail import send_mail
from django.conf import settings
from .meet import create_meet
from django.contrib.auth.password_validation import validate_password
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from .models import ExchangeRequest, Review


CATEGORIES = ["Programming", "Graphic Design", "Communication", "Photography",
              "Video Editing", "Microsoft Office", "Language Learning", "Other"]


def home(request):
    return render(request, 'core/home.html')


def explore(request):
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    searched = bool(query or category)
    skills = []

    if searched:
        # blocked users (is_active=False) are hidden from search
        skills = Skill.objects.filter(
            skill_type='OFFER', user__is_active=True
        ).select_related('user')

        if query:
            skills = skills.filter(
                Q(skill_name__icontains=query) |
                Q(category__icontains=query) |
                Q(description__icontains=query)
            )

        if category:
            skills = skills.filter(category=category)

        # don't show the logged-in user their own skills
        if request.user.is_authenticated:
            skills = skills.exclude(user=request.user)

    return render(request, 'core/explore.html', {
        'skills': skills,
        'query': query,
        'category': category,
        'searched': searched,
    })


def how_it_works(request):
    return render(request, 'core/how_it_works.html')


def about(request):
    return render(request, 'core/about.html')


# ---------- PROFILE ----------

@login_required
def my_profile(request):
    profile, created = StudentProfile.objects.get_or_create(
        user=request.user
    )

    offered_skills = Skill.objects.filter(
        user=request.user,
        skill_type='OFFER'
    )

    wanted_skills = Skill.objects.filter(
        user=request.user,
        skill_type='WANT'
    )

    return render(request, 'core/profile.html', {
        'profile': profile,
        'offered_skills': offered_skills,
        'wanted_skills': wanted_skills,
    })


@login_required
def edit_profile(request):
    profile, created = StudentProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        department = request.POST.get('department', '').strip()
        semester = request.POST.get('semester', '').strip()
        bio = request.POST.get('bio', '').strip()
        phone = request.POST.get('phone', '').strip().replace(' ', '').replace('-', '')

        # Phone is optional, but if given it must look valid: 7-15 digits, optional leading +
        if phone and not re.fullmatch(r'\+?\d{7,15}', phone):
            return render(request, 'core/edit_profile.html', {
                'profile': profile,
                'error': 'Enter a valid phone number (digits only, optional + at the start).'
            })

        name_parts = full_name.split(maxsplit=1)
        request.user.first_name = name_parts[0] if name_parts else ''
        request.user.last_name = name_parts[1] if len(name_parts) > 1 else ''
        request.user.save()

        profile.department = department
        profile.semester = semester
        profile.bio = bio
        profile.phone = phone
        profile.save()

        return redirect('profile')

    return render(request, 'core/edit_profile.html', {'profile': profile})


# ---------- AUTH ----------
def register(request):
    if request.method == 'POST':

        full_name = request.POST.get('full_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        User = get_user_model()

        def show_error(msg):
            return render(request, 'core/register.html', {'error': msg})

        # Blank username
        if not username:
            return show_error('Username is required.')

        # Username already exists
        if User.objects.filter(username__iexact=username).exists():
            return show_error('This username is already taken.')

        # Email required + valid format
        if not email:
            return show_error('Email is required.')

        try:
            validate_email(email)
        except ValidationError:
            return show_error('Enter a valid email address.')

        # Email already exists
        if User.objects.filter(email__iexact=email).exists():
            return show_error('This email is already registered.')

        # Passwords match
        if password != confirm_password:
            return show_error('Passwords do not match.')

        try:
            validate_password(password, User(username=username, email=email))
        except ValidationError as e:
            return show_error(' '.join(e.messages))

        # Split name (safe even if blank)
        name_parts = full_name.split(maxsplit=1)
        first_name = name_parts[0] if name_parts else ''
        last_name = name_parts[1] if len(name_parts) > 1 else ''

        # Create account + profile together; if either fails, nothing is saved
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )
                StudentProfile.objects.create(user=user)
        except IntegrityError:
            # Double submit or race condition
            return show_error('This username is already taken.')

        auth_login(request, user)
        return redirect('home')

    return render(request, 'core/register.html')


def login_view(request):
    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        # Check user credentials
        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            auth_login(request, user)
            return redirect('home')
        else:
            return render(request, 'core/login.html', {
                'error': 'Invalid username or password.'
            })

    return render(request, 'core/login.html')


def logout_view(request):
    if request.method == 'POST':
        auth_logout(request)

    return redirect('home')


# ---------- SKILLS ----------

@login_required
def edit_skill(request, pk):
    skill = get_object_or_404(Skill, pk=pk, user=request.user)
    if request.method == "POST":
        skill.skill_name = request.POST.get("skill_name")
        skill.skill_type = request.POST.get("skill_type")
        skill.category = request.POST.get("category")
        skill.description = request.POST.get("description", "")
        skill.save()
        return redirect('profile')
    return render(request, 'core/edit_skill.html', {'skill': skill, 'categories': CATEGORIES})


@login_required
def add_skill(request):
    if request.method == 'POST':

        skill_name = request.POST.get('skill_name', '').strip()
        skill_type = request.POST.get('skill_type')
        category = request.POST.get('category')
        description = request.POST.get('description', '').strip()

        if skill_name and skill_type and category:
            Skill.objects.create(
                user=request.user,
                skill_name=skill_name,
                skill_type=skill_type,
                category=category,
                description=description
            )
            return redirect('profile')

    return render(request, 'core/add_skill.html')


@login_required
def delete_skill(request, pk):
    skill = get_object_or_404(Skill, pk=pk, user=request.user)  # only the owner can delete
    if request.method == "POST":
        skill.delete()
    return redirect('profile')


@login_required
def delete_account(request):
    if request.method == "POST":
        user = request.user
        auth_logout(request)   # log out first
        user.delete()          # then delete the account
    return redirect('home')


@login_required
def skill_detail(request, pk):
    # blocked users' skills return 404, so nobody can open the page or send a request
    skill = get_object_or_404(Skill, pk=pk, skill_type='OFFER', user__is_active=True)
    teacher_profile = StudentProfile.objects.filter(user=skill.user).first()
    is_own_skill = (skill.user == request.user)

    my_offers = Skill.objects.filter(user=request.user, skill_type='OFFER')

    already_requested = ExchangeRequest.objects.filter(
        sender=request.user,
        requested_skill=skill,
        status='PENDING'
    ).exists()

    error = None

    if request.method == 'POST' and not is_own_skill and not already_requested:
        offered_id = request.POST.get('offered_skill')
        message = request.POST.get('message', '').strip()

        offered_skill = None
        if offered_id:
            offered_skill = Skill.objects.filter(
                pk=offered_id, user=request.user, skill_type='OFFER'
            ).first()

        # "What can you teach in return?" is compulsory
        if not offered_skill:
            error = 'Please choose a skill you can teach in return.'
        else:
            req = ExchangeRequest.objects.create(
                sender=request.user,
                receiver=skill.user,
                requested_skill=skill,
                offered_skill=offered_skill,
                message=message
            )

            send_notification(
                'New skill exchange request on SkillBridge',
                f'Hi {skill.user.first_name or skill.user.username},\n\n'
                f'{request.user.first_name or request.user.username} wants to learn '
                f'"{skill.skill_name}" from you.\n\n'
                f'Message: {message or "(no message)"}\n\n'
                f'Log in to SkillBridge and check your Requests page to accept or reject.',
                skill.user,
            )
            return redirect('skill_detail', pk=skill.pk)

    return render(request, 'core/skill_detail.html', {
        'skill': skill,
        'teacher_profile': teacher_profile,
        'is_own_skill': is_own_skill,
        'my_offers': my_offers,
        'already_requested': already_requested,
        'error': error,
    })


# ---------- REQUESTS ----------

def get_user_requests(user):
    # requests involving a blocked user are hidden
    received = ExchangeRequest.objects.filter(
        receiver=user, sender__is_active=True
    ).select_related(
        'sender__studentprofile', 'receiver', 'requested_skill', 'offered_skill'
    ).order_by('-created_at')

    sent = ExchangeRequest.objects.filter(
        sender=user, receiver__is_active=True
    ).select_related(
        'receiver__studentprofile', 'sender', 'requested_skill', 'offered_skill'
    ).order_by('-created_at')

    return received, sent


@login_required
def my_requests(request):
    received, sent = get_user_requests(request.user)

    return render(request, 'core/requests.html', {
        'received': received[:2],            # only latest 2
        'sent': sent[:2],
        'received_total': received.count(),
        'sent_total': sent.count(),
        'pending_count': received.filter(status='PENDING').count(),
    })


@login_required
def all_requests(request):
    received, sent = get_user_requests(request.user)
    current = request.GET.get('filter', 'all')

  
    if current == 'completed':
        received = received.filter(status='COMPLETED')
        sent = sent.filter(status='COMPLETED')
    elif current == 'cancelled':
        received = received.filter(status='CANCELLED')
        sent = sent.filter(status='CANCELLED')

    return render(request, 'core/requests.html', {
        'received': received,
        'sent': sent,
        'received_total': received.count(),
        'sent_total': sent.count(),
        'show_all': True,
        'current': current,
    })


@login_required
def respond_request(request, pk, action):
    req = get_object_or_404(
        ExchangeRequest, pk=pk, receiver=request.user, sender__is_active=True
    )

    if request.method == "POST" and req.status == 'PENDING':
        if action == 'accept':
            req.status = 'ACCEPTED'
            req.save()
            send_notification(
                'Your request was accepted!',
                f'Hi {req.sender.first_name or req.sender.username},\n\n'
                f'{req.receiver.first_name or req.receiver.username} accepted your request '
                f'for "{req.requested_skill.skill_name}".\n\n'
                f'Log in to SkillBridge and check your Requests page for the details.',
                req.sender,
            )
        elif action == 'reject':
            req.status = 'REJECTED'
            req.save()
            send_notification(
                'Your request was declined',
                f'Hi {req.sender.first_name or req.sender.username},\n\n'
                f'Unfortunately your request for "{req.requested_skill.skill_name}" '
                f'was declined. You can explore other skills on SkillBridge.',
                req.sender,
            )

    return redirect('my_requests')


@login_required
def cancel_request(request, pk):
    req = get_object_or_404(ExchangeRequest, pk=pk, sender=request.user, status='PENDING')
    if request.method == "POST":
        req.status = 'CANCELLED'
        req.save()
    return redirect('my_requests')

@login_required
def complete_request(request, pk):
    req = get_object_or_404(
        ExchangeRequest.objects.filter(Q(sender=request.user) | Q(receiver=request.user)),
        pk=pk, status='ACCEPTED', time_confirmed=True
    )
    if request.method == "POST":
        if request.user == req.receiver:
            req.receiver_done = True
        else:
            req.sender_done = True
        if req.receiver_done and req.sender_done:
            req.status = 'COMPLETED'
        req.save()
        if req.status == 'COMPLETED':
            return redirect('certificate', pk=req.pk)
    return redirect('my_requests')


@login_required
def public_profile(request, username):
    User = get_user_model()
    # blocked users' profiles return 404
    profile_user = get_object_or_404(User, username=username, is_active=True)
    profile = StudentProfile.objects.filter(user=profile_user).first()

    offered_skills = Skill.objects.filter(user=profile_user, skill_type='OFFER')
    wanted_skills = Skill.objects.filter(user=profile_user, skill_type='WANT')

    return render(request, 'core/public_profile.html', {
        'profile_user': profile_user,
        'profile': profile,
        'offered_skills': offered_skills,
        'wanted_skills': wanted_skills,
        'is_me': profile_user == request.user,
    })


# ---------- ADMIN ----------

@staff_member_required
def admin_dashboard(request):
    User = get_user_model()
    students = User.objects.filter(is_staff=False).order_by('-date_joined')

    return render(request, 'core/admin_dashboard.html', {
        'total_users': students.count(),
        'total_skills': Skill.objects.count(),
        'total_requests': ExchangeRequest.objects.count(),
        'pending': ExchangeRequest.objects.filter(status='PENDING').count(),
        'completed': ExchangeRequest.objects.filter(status='COMPLETED').count(),
        'users': students,
        'skills': Skill.objects.select_related('user').order_by('-id'),
        'requests': ExchangeRequest.objects.select_related(
            'sender', 'receiver', 'requested_skill'
        ).order_by('-created_at')[:20],
    })


@staff_member_required
def admin_toggle_user(request, pk):
    if request.method == 'POST':
        User = get_user_model()
        user = get_object_or_404(User, pk=pk, is_staff=False)
        user.is_active = not user.is_active
        user.save()
    return redirect('admin_dashboard')


@staff_member_required
def admin_delete_skill(request, pk):
    if request.method == 'POST':
        get_object_or_404(Skill, pk=pk).delete()
    return redirect('admin_dashboard')


def send_notification(subject, message, to_user):
    """Send an email, never crash the site if it fails."""
    if not to_user.email:
        return
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [to_user.email])
    except Exception:
        pass

from datetime import datetime, timedelta
from django.contrib import messages
from django.utils import timezone

def is_busy(req, when):
    people = [req.sender, req.receiver]
    gap = timedelta(hours=1)
    return ExchangeRequest.objects.filter(
        Q(sender__in=people) | Q(receiver__in=people),
        status='ACCEPTED', time_confirmed=True,
        scheduled_at__gt=when - gap, scheduled_at__lt=when + gap,
    ).exclude(pk=req.pk).exists()


@login_required
def schedule_request(request, pk):
    req = get_object_or_404(
        ExchangeRequest.objects.filter(Q(sender=request.user) | Q(receiver=request.user)),
        pk=pk, status='ACCEPTED'
    )
    if request.method != "POST" or req.time_confirmed:
        return redirect('my_requests')

    try:
        if request.user == req.receiver:    # teacher offers slots
            times = [timezone.make_aware(datetime.fromisoformat(v))
                     for v in request.POST.getlist('slot') if v]
            if not times:
                messages.error(request, 'No time received. Fill both date and time.')
                return redirect('my_requests')
            if any(t <= timezone.now() for t in times):
                messages.error(request, 'That time is in the past.')
                return redirect('my_requests')
            if any(is_busy(req, t) for t in times):
                messages.error(request, 'is_busy says you are not free.')
                return redirect('my_requests')
            req.slot1, req.slot2, req.slot3 = (times + [None, None, None])[:3]
            req.save()
            send_notification('Choose a session time',
                              'Your teacher offered time slots. Check your Requests page.',
                              req.sender)
            messages.success(request, 'Slots sent! Waiting for the student to pick one.')
        else:                               # student picks one
            when = datetime.fromisoformat(request.POST.get('pick', ''))
            if when not in req.slots or when <= timezone.now() or is_busy(req, when):
                messages.error(request, 'That slot is no longer available.')
                return redirect('my_requests')
            req.scheduled_at = when
            req.time_confirmed = True
            req.save()

            # create the Meet link
            try:
                req.meet_link = create_meet(req)
                req.save()
            except Exception as e:
                print('Meet error:', e)
                messages.error(request, 'Time confirmed, but the Meet link could not be created.')

            send_notification('Session time confirmed',
                              f'Confirmed for {timezone.localtime(when):%d %b %Y, %I:%M %p}.',
                              req.receiver)
    except ValueError:
        messages.error(request, 'Pick a valid date and time.')
    return redirect('my_requests')

@login_required
def certificate(request, pk):
    req = get_object_or_404(
        ExchangeRequest.objects.filter(Q(sender=request.user) | Q(receiver=request.user)),
        pk=pk, status='COMPLETED'
    )
    if request.user == req.sender:
        skill, teacher = req.requested_skill, req.receiver
    else:
        skill, teacher = req.offered_skill, req.sender
    if not skill:
        return redirect('my_requests')
    return render(request, 'core/certificate.html',
                  {'req': req, 'skill': skill, 'teacher': teacher})


@login_required
def add_review(request, pk):
    ex = get_object_or_404(ExchangeRequest, pk=pk, status='COMPLETED')
    if request.user == ex.sender:
        other = ex.receiver
    elif request.user == ex.receiver:
        other = ex.sender
    else:
        return redirect('my_requests')
    if Review.objects.filter(exchange=ex, reviewer=request.user).exists():
        messages.info(request, 'You already reviewed this exchange.')
        return redirect('my_requests')
    if request.method == 'POST':
        rating = request.POST.get('rating')
        if rating in ['1', '2', '3', '4', '5']:
            Review.objects.update_or_create(
                exchange=ex, reviewer=request.user,
                defaults={'reviewee': other, 'rating': int(rating),
                          'comment': request.POST.get('comment', '')})
            messages.success(request, 'Review saved!')
            return redirect('my_requests')

    return render(request, 'core/add_review.html', {'other': other})