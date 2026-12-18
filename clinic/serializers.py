from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken, TokenError

from .models import Doctor, Patient, PatientDoctorMapping, User
from .schema import example


@example("Register", name="Sample", email="user@example.test", password="<choose a unique passphrase>")
class Register(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    class Meta:
        model = User
        fields = ["id", "name", "email", "password"]

    def validate(self, attrs):
        attrs["email"] = attrs["email"].lower()
        validate_password(attrs["password"], User(name=attrs["name"], email=attrs["email"]))
        return attrs

    def create(self, validated_data):
        try:
            with transaction.atomic():
                return User.objects.create_user(**validated_data)
        except IntegrityError:
            if User.objects.filter(email=validated_data["email"]).exists():
                raise serializers.ValidationError({"email": ["Email already registered."]})
            raise


class Login(TokenObtainPairSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password"].trim_whitespace = False


class Logout(serializers.Serializer):
    refresh = serializers.CharField(write_only=True)

    def validate_refresh(self, value):
        try:
            token = RefreshToken(value)
            if str(token["user_id"]) != str(self.context["request"].user.pk):
                raise serializers.ValidationError("Invalid refresh token.")
            return token
        except (TokenError, KeyError):
            raise serializers.ValidationError("Invalid refresh token.")


@example(
    "PatientData",
    name="Sample",
    gender="other",
    date_of_birth="1990-01-01",
    phone_number="5550100",
    address="Test Road",
)
class PatientData(serializers.ModelSerializer):
    email = serializers.EmailField(required=False, allow_blank=True, default="", max_length=254)

    class Meta:
        model = Patient
        fields = [
            "id",
            "created_by",
            "name",
            "phone_number",
            "date_of_birth",
            "gender",
            "address",
            "email",
            "blood_group",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_by"]
        extra_kwargs = {"blood_group": {"default": ""}}

    def validate_date_of_birth(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("Birth date cannot be in the future.")
        return value


@example(
    "DoctorData",
    name="Sample",
    specialization="Neurology",
    hospital_name="Example",
    email="doc@example.test",
    phone_number="5550101",
)
class DoctorData(serializers.ModelSerializer):
    class Meta:
        model = Doctor
        fields = [
            "id",
            "created_by",
            "name",
            "specialization",
            "phone_number",
            "hospital_name",
            "email",
            "years_of_experience",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_by"]
        extra_kwargs = {"years_of_experience": {"default": None}}


@example("Assignment", patient=1, doctor=2)
class Assignment(serializers.ModelSerializer):
    patient = serializers.PrimaryKeyRelatedField(
        queryset=Patient.objects.none(), pk_field=serializers.IntegerField(min_value=1, max_value=2**63 - 1)
    )
    doctor = serializers.PrimaryKeyRelatedField(
        queryset=Doctor.objects.all(), pk_field=serializers.IntegerField(min_value=1, max_value=2**63 - 1)
    )

    class Meta:
        model = PatientDoctorMapping
        fields = ["id", "patient", "doctor", "assigned_at"]
        validators = []

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            fields["patient"].queryset = Patient.objects.filter(created_by=request.user)
        return fields

    def create(self, validated_data):
        try:
            with transaction.atomic():
                return PatientDoctorMapping.objects.create(**validated_data)
        except IntegrityError:
            raise serializers.ValidationError("Duplicate assignment or record no longer exists.")
