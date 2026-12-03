from rest_framework.routers import DefaultRouter

router = DefaultRouter()
# Each app registers its viewsets here, e.g. router.register("members", MemberViewSet)

urlpatterns = router.urls