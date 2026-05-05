from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Q
from .models import Post, Profile, Like, Comment, Notification
from .forms import SignUpForm, ProfileUpdateForm, UserUpdateForm, PostForm, CommentForm


# ─── Authentication ──────────────────────────────────────────────────────────

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('feed')
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to Pulse, {user.username}! 🎉')
            return redirect('feed')
    else:
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('feed')
    error = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            next_url = request.GET.get('next', 'feed')
            return redirect(next_url)
        else:
            error = 'Invalid username or password. Please try again.'
    return render(request, 'registration/login.html', {'error': error})


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


# ─── Feed ─────────────────────────────────────────────────────────────────────

def _get_suggested_users(user, limit=5):
    """Return users the current user is not yet following."""
    following_ids = user.following.values_list('user__id', flat=True)
    return User.objects.exclude(id=user.id).exclude(
        id__in=following_ids
    ).select_related('profile').order_by('?')[:limit]


@login_required
def feed_view(request):
    user = request.user
    tab = request.GET.get('tab', 'global')  # 'global' or 'following'

    if tab == 'following':
        following_ids = user.following.values_list('user__id', flat=True)
        posts = Post.objects.filter(
            Q(author__in=following_ids) | Q(author=user)
        ).select_related('author', 'author__profile').prefetch_related('likes', 'comments')
    else:
        # Global feed — all posts from everyone
        posts = Post.objects.all().select_related(
            'author', 'author__profile'
        ).prefetch_related('likes', 'comments')

    liked_post_ids = Like.objects.filter(user=user).values_list('post_id', flat=True)
    post_form = PostForm()
    unread_notifications = Notification.objects.filter(recipient=user, is_read=False).count()

    return render(request, 'core/feed.html', {
        'posts': posts,
        'liked_post_ids': set(liked_post_ids),
        'post_form': post_form,
        'active_tab': tab,
        'unread_notifications': unread_notifications,
        'suggested_users': _get_suggested_users(user),
    })


@login_required
def explore_view(request):
    """Show all recent posts from everyone."""
    user = request.user
    query = request.GET.get('q', '')
    if query:
        posts = Post.objects.filter(
            Q(content__icontains=query) | Q(author__username__icontains=query)
        ).select_related('author', 'author__profile')
        users = User.objects.filter(
            Q(username__icontains=query) | Q(first_name__icontains=query) | Q(last_name__icontains=query)
        ).exclude(id=user.id).select_related('profile')
    else:
        posts = Post.objects.all().select_related('author', 'author__profile')
        users = []

    liked_post_ids = Like.objects.filter(user=user).values_list('post_id', flat=True)
    unread_notifications = Notification.objects.filter(recipient=user, is_read=False).count()

    return render(request, 'core/explore.html', {
        'posts': posts,
        'liked_post_ids': set(liked_post_ids),
        'query': query,
        'users': users,
        'unread_notifications': unread_notifications,
        'suggested_users': _get_suggested_users(user),
    })


# ─── Posts ────────────────────────────────────────────────────────────────────

@login_required
@require_POST
def create_post(request):
    form = PostForm(request.POST, request.FILES)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        messages.success(request, 'Your post is live! ✨')
    else:
        messages.error(request, 'Could not create post. Please check your input.')
    return redirect('feed')


@login_required
def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    comment_form = CommentForm()
    liked_post_ids = Like.objects.filter(user=request.user).values_list('post_id', flat=True)
    unread_notifications = Notification.objects.filter(recipient=request.user, is_read=False).count()

    if request.method == 'POST':
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            return redirect('post_detail', post_id=post.id)

    return render(request, 'core/post_detail.html', {
        'post': post,
        'comment_form': comment_form,
        'liked_post_ids': set(liked_post_ids),
        'unread_notifications': unread_notifications,
        'suggested_users': _get_suggested_users(request.user),
    })


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, author=request.user)
    post.delete()
    messages.success(request, 'Post deleted.')
    return redirect('feed')


@login_required
@require_POST
def toggle_like(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    like, created = Like.objects.get_or_create(post=post, user=request.user)
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
    return JsonResponse({'liked': liked, 'count': post.likes_count()})


@login_required
@require_POST
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        return JsonResponse({
            'success': True,
            'username': request.user.username,
            'content': comment.content,
            'created_at': comment.created_at.strftime('%b %d, %Y'),
            'count': post.comments_count(),
            'avatar_url': request.user.profile.get_avatar_url(),
        })
    return JsonResponse({'success': False, 'error': 'Invalid comment.'}, status=400)


# ─── Profiles ─────────────────────────────────────────────────────────────────

@login_required
def profile_view(request, username):
    profile_user = get_object_or_404(User, username=username)
    profile = profile_user.profile
    posts = Post.objects.filter(author=profile_user).select_related('author', 'author__profile')
    liked_post_ids = Like.objects.filter(user=request.user).values_list('post_id', flat=True)
    is_following = profile.followers.filter(id=request.user.id).exists()
    unread_notifications = Notification.objects.filter(recipient=request.user, is_read=False).count()

    return render(request, 'core/profile.html', {
        'profile_user': profile_user,
        'profile': profile,
        'posts': posts,
        'liked_post_ids': set(liked_post_ids),
        'is_following': is_following,
        'unread_notifications': unread_notifications,
        'suggested_users': _get_suggested_users(request.user),
    })


@login_required
def edit_profile(request):
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile', username=request.user.username)
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=request.user.profile)

    unread_notifications = Notification.objects.filter(recipient=request.user, is_read=False).count()

    return render(request, 'core/edit_profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'unread_notifications': unread_notifications,
        'suggested_users': _get_suggested_users(request.user),
    })


@login_required
@require_POST
def toggle_follow(request, username):
    target_user = get_object_or_404(User, username=username)
    if target_user == request.user:
        return JsonResponse({'error': 'Cannot follow yourself.'}, status=400)

    profile = target_user.profile
    if profile.followers.filter(id=request.user.id).exists():
        profile.followers.remove(request.user)
        following = False
    else:
        profile.followers.add(request.user)
        following = True
        # Send follow notification
        Notification.objects.create(
            recipient=target_user,
            sender=request.user,
            notification_type='follow',
        )

    return JsonResponse({
        'following': following,
        'followers_count': profile.followers_count(),
    })


# ─── Notifications ────────────────────────────────────────────────────────────

@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(
        recipient=request.user
    ).select_related('sender', 'sender__profile', 'post')

    # Mark all as read
    notifications.filter(is_read=False).update(is_read=True)

    return render(request, 'core/notifications.html', {
        'notifications': notifications,
        'unread_notifications': 0,
        'suggested_users': _get_suggested_users(request.user),
    })
