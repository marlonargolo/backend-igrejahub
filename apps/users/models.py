from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import AbstractBaseUser
from django.db import models
from django.utils import timezone

MAX_FAILED_ATTEMPTS = 5
LOCK_DURATION_MINUTES = 15


class UserManager(models.Manager):
    def create_user(self, email, password=None, **extra_fields):
        user = self.model(email=email, **extra_fields)
        if password:
            user.password = make_password(password)
        user.save(using=self._db)
        return user

    def get_by_natural_key(self, email):
        """Exigido pelo ModelBackend.authenticate() do Django (usado pelo
        login do /admin/) — nossa API REST nunca passava por aqui, só
        validava o JWT, então essa lacuna nunca tinha aparecido antes."""
        return self.get(**{self.model.USERNAME_FIELD: email})


class User(AbstractBaseUser):
    name = models.CharField(max_length=200)
    email = models.CharField(max_length=100, unique=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    organization_id = models.BigIntegerField()
    # Igreja do usuário. Null apenas para ROOT (acesso a toda a organização).
    church_id = models.BigIntegerField(null=True, blank=True)
    # Congregação do usuário (opcional). Null = acesso à Igreja toda (admin,
    # pastor principal, tesoureiro da sede). Preenchido = acesso restrito à
    # congregação (pastor_congregacao, membro).
    congregation_id = models.BigIntegerField(null=True, blank=True)
    # true (padrão) = pode ver a Igreja inteira, além de poder "entrar" em
    # qualquer Congregação dela. false = restrito só às Congregações em
    # UserCongregationAccess — nunca vê a Igreja inteira, mesmo sem
    # congregation_id fixo.
    access_main_church = models.BooleanField(default=True)
    active = models.BooleanField(default=True)
    verified = models.BooleanField(default=False)
    # DELETE /users/{id} é uma ação diferente de disable (soft, permanente,
    # vs. active=False que é reversível) — gap confirmado entre frontend e
    # o backend anterior (users.service.ts chama DELETE mas o controller
    # Java nunca teve esse endpoint); corrigido aqui.
    deleted = models.BooleanField(default=False)
    failed_attempts = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    last_login_at = models.DateTimeField(null=True, blank=True)
    last_login_ip = models.CharField(max_length=45, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    roles = models.ManyToManyField(
        "roles.Role", related_name="users", through="UserRole", blank=True
    )
    individual_permissions = models.ManyToManyField(
        "permissions.Permission",
        related_name="+",
        through="UserPermission",
        blank=True,
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.email

    @property
    def is_active(self):
        return self.active

    @property
    def is_staff(self):
        """Gate de acesso ao /admin/ nativo do Django: só ROOT entra, usando
        o mesmo sistema de permissões próprio (não o auth.Permission do
        Django, que esta app não usa)."""
        return self.is_root()

    @property
    def is_superuser(self):
        return self.is_root()

    def has_perm(self, perm, obj=None):
        return self.is_root()

    def has_module_perms(self, app_label):
        return self.is_root()

    def is_locked(self):
        return self.locked_until is not None and self.locked_until > timezone.now()

    def increment_failed_attempts(self):
        self.failed_attempts += 1
        if self.failed_attempts >= MAX_FAILED_ATTEMPTS:
            self.locked_until = timezone.now() + timezone.timedelta(minutes=LOCK_DURATION_MINUTES)

    def reset_failed_attempts(self):
        self.failed_attempts = 0
        self.locked_until = None

    def permission_names(self):
        """União das permissões vindas das roles + permissões individuais
        (tabela user_permissions) — mesma lógica do CustomUserDetailsService
        do backend anterior."""
        if not hasattr(self, "_permission_names_cache"):
            role_perms = set(
                self.roles.filter(active=True)
                .values_list("permissions__name", flat=True)
            )
            role_perms.discard(None)
            individual_perms = set(
                self.individual_permissions.filter(active=True).values_list(
                    "name", flat=True
                )
            )
            self._permission_names_cache = role_perms | individual_perms
        return self._permission_names_cache

    def has_permission(self, name):
        return name in self.permission_names()

    def role_names(self):
        return list(self.roles.filter(active=True).values_list("name", flat=True))

    def is_root(self):
        return self.has_permission("ROOT_ACCESS")


class UserRole(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id")
    role = models.ForeignKey("roles.Role", on_delete=models.CASCADE, db_column="role_id")

    class Meta:
        db_table = "user_roles"
        unique_together = ("user", "role")


class UserPermission(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id")
    permission = models.ForeignKey(
        "permissions.Permission", on_delete=models.CASCADE, db_column="permission_id"
    )

    class Meta:
        db_table = "user_permissions"
        unique_together = ("user", "permission")


class UserChurchAccess(models.Model):
    """Igrejas às quais o usuário tem acesso explícito (ex.: usado por ROOT
    para transferências entre Igrejas)."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id")
    church_id = models.BigIntegerField()

    class Meta:
        db_table = "user_church_access"
        unique_together = ("user", "church_id")


class UserCongregationAccess(models.Model):
    """Congregações às quais o usuário tem acesso explícito quando
    access_main_church=False."""

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, db_column="user_id", related_name="congregation_access"
    )
    congregation_id = models.BigIntegerField()

    class Meta:
        db_table = "user_congregation_access"
        unique_together = ("user", "congregation_id")
