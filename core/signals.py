from django.db.models.signals import post_save
from django.contrib.auth.models import User
from django.dispatch import receiver
from .models import Profile, Like, Comment, Notification


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    """Automatically create a Profile when a new User is registered."""
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_profile(sender, instance, **kwargs):
    """Save the Profile whenever the User is saved."""
    instance.profile.save()


@receiver(post_save, sender=Like)
def create_like_notification(sender, instance, created, **kwargs):
    """Send notification when someone likes a post."""
    if created and instance.user != instance.post.author:
        Notification.objects.get_or_create(
            recipient=instance.post.author,
            sender=instance.user,
            notification_type='like',
            post=instance.post,
        )


@receiver(post_save, sender=Comment)
def create_comment_notification(sender, instance, created, **kwargs):
    """Send notification when someone comments on a post."""
    if created and instance.author != instance.post.author:
        Notification.objects.create(
            recipient=instance.post.author,
            sender=instance.author,
            notification_type='comment',
            post=instance.post,
        )
