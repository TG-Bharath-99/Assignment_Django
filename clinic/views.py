import logging

from django.db import DatabaseError, connection
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import filters, generics, permissions, serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Doctor, Patient, PatientDoctorMapping
from .permissions import DirectoryAccess, Owner
from .serializers import Assignment, DoctorData, Login, Logout, PatientData, Register


class Registration(generics.CreateAPIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"
    serializer_class = Register


class SignIn(TokenObtainPairView):
    serializer_class = Login
    throttle_scope = "auth"

    @extend_schema(
        responses=inline_serializer(
            "Pair",
            fields={"access": serializers.CharField(), "refresh": serializers.CharField()},
        )
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class Refresh(TokenRefreshView):
    throttle_scope = "auth"


class SignOut(generics.GenericAPIView):
    serializer_class = Logout

    @extend_schema(responses={204: None})
    def post(self, request):
        data = self.get_serializer(data=request.data)
        data.is_valid(raise_exception=True)
        data.validated_data["refresh"].blacklist()
        return Response(status=204)


class Records(viewsets.ModelViewSet):
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class Patients(Records):
    serializer_class = PatientData
    permission_classes = [permissions.IsAuthenticated, Owner]
    queryset = Patient.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return Patient.objects.filter(created_by=self.request.user)


class Doctors(Records):
    serializer_class = DoctorData
    permission_classes = [permissions.IsAuthenticated, DirectoryAccess]
    queryset = Doctor.objects.all()
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "specialization"]

    def filter_queryset(self, queryset):
        return super().filter_queryset(queryset) if self.action == "list" else queryset


class Assignments(generics.ListCreateAPIView):
    serializer_class = Assignment
    queryset = PatientDoctorMapping.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return PatientDoctorMapping.objects.filter(patient__created_by=self.request.user)


class AssignmentDetail(generics.GenericAPIView):
    serializer_class = DoctorData
    queryset = Doctor.objects.none()

    @extend_schema(operation_id="assigned_doctors", description="Use the patient ID.", responses=DoctorData(many=True))
    def get(self, request, id):
        patient = get_object_or_404(Patient, pk=id, created_by=request.user)
        doctors = Doctor.objects.filter(patientdoctormapping__patient=patient)
        page = self.paginate_queryset(doctors)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    @extend_schema(operation_id="remove_assignment", description="Use the mapping ID.", responses={204: None})
    def delete(self, request, id):
        mapping = get_object_or_404(PatientDoctorMapping, pk=id, patient__created_by=request.user)
        mapping.delete()
        return Response(status=204)


class Status(serializers.Serializer):
    status = serializers.CharField()


class Health(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_classes = []

    @extend_schema(responses=Status)
    def get(self, request):
        return Response({"status": "ok"})


class Ready(Health):
    @extend_schema(responses={200: Status, 503: Status})
    def get(self, request):
        try:
            connection.ensure_connection()
            if connection.is_usable():
                return Response({"status": "ready"})
        except DatabaseError:
            pass
        logging.getLogger("clinic.database_unavailable").warning("unavailable")
        return Response({"status": "unavailable"}, status=503)
