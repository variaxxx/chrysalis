from dishka import Provider, Scope, provide

from .repositories.profiles import ProfileRepository
from .services.profiles import ProfileService


class ProfilesProvider(Provider):
    """Register the profile repository and service."""

    scope = Scope.APP

    repository = provide(ProfileRepository)
    service = provide(ProfileService)
