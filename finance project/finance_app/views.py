from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.models import User
from .models import UserProfile, Transaction, FinancialInsight
from .serializers import UserSerializer, UserProfileSerializer, TransactionSerializer, FinancialInsightSerializer
from .services.ai_service import AIService
import pandas as pd
import csv
import io
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

class RegisterView(APIView):
    permission_classes = (permissions.AllowAny,)
    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            UserProfile.objects.create(user=user)
            refresh = RefreshToken.for_user(user)
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return Transaction.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        description = self.request.data.get('description', '')
        predicted_cat = AIService.predict_category(description)
        serializer.save(user=self.request.user, predicted_category=predicted_cat)

class DashboardDataView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        user = request.user
        transactions = Transaction.objects.filter(user=user)
        df = pd.DataFrame(list(transactions.values()))
        
        if df.empty:
            return Response({
                'total_income': 0,
                'total_expense': 0,
                'insights': [],
                'anomalies': []
            })

        # Calculate metrics
        total_income = df[df['transaction_type'] == 'Income']['amount'].sum()
        total_expense = df[df['transaction_type'] == 'Expense']['amount'].sum()
        
        # AI Insights
        profile = UserProfile.objects.get(user=user)
        insights = AIService.generate_insights(user, df, profile)
        
        # Anomalies
        anomalies = AIService.detect_anomalies(df)

        return Response({
            'total_income': total_income,
            'total_expense': total_expense,
            'savings': total_income - total_expense,
            'health_score': self.calculate_health_score(total_income, total_expense),
            'insights': insights,
            'anomalies': anomalies,
        })

    def calculate_health_score(self, income, expense):
        if income == 0: return 0
        savings_ratio = (income - expense) / income
        score = savings_ratio * 100
        return max(0, min(100, int(score)))

class CSVUploadView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file uploaded'}, status=status.HTTP_400_BAD_REQUEST)
        
        decoded_file = file.read().decode('utf-8')
        io_string = io.StringIO(decoded_file)
        reader = csv.DictReader(io_string)
        
        transactions = []
        for row in reader:
            # Simple assumption: CSV has amount, type, category, date, description
            transactions.append(Transaction(
                user=request.user,
                amount=row['amount'],
                transaction_type=row['transaction_type'],
                category=row['category'],
                date=row['date'],
                description=row.get('description', ''),
                predicted_category=AIService.predict_category(row.get('description', ''))
            ))
        Transaction.objects.bulk_create(transactions)
        return Response({'status': 'Success', 'count': len(transactions)})

class ExportPDFView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="finance_report.pdf"'
        
        p = canvas.Canvas(response, pagesize=letter)
        p.drawString(100, 750, f"Financial Report for {request.user.username}")
        
        transactions = Transaction.objects.filter(user=request.user).order_by('-date')[:20]
        y = 700
        for tx in transactions:
            p.drawString(100, y, f"{tx.date} - {tx.description}: {tx.amount} ({tx.transaction_type})")
            y -= 20
            if y < 50:
                p.showPage()
                y = 800
        
        p.showPage()
        p.save()
        return response
