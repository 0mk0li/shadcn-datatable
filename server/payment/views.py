from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_list_or_404, get_object_or_404
from django.db import transaction
from django.db.models import Max, F
from payment.serializers import PaymentSerializer
from payment.models import Payments


class PaymentList(APIView):
    def get(self, request):
        payments = get_list_or_404(Payments.objects.order_by("order"))
        serializer = PaymentSerializer(payments, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = PaymentSerializer(data=request.data)
        requested_order = request.data.get("order") or 0
        try:
            if serializer.is_valid():
                with transaction.atomic():
                    if requested_order == 0:
                        max_order = Payments.objects.aggregate(Max("order"))[
                            "order__max"
                        ]
                        serializer.validated_data["order"] = (max_order or 0) + 1
                    else:
                        Payments.objects.filter(order__gte=requested_order).update(
                            order=F("order") + 1
                        )
                    serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PaymentActions(APIView):
    def patch(self, request, pk):
        instance = Payments.objects.filter(pk=pk).first()
        new_order = request.data.get("order")
        mode = request.data.get("mode", "shift")
        if not instance:
            return Response(status=status.HTTP_404_NOT_FOUND)

        if not new_order:
            serializer = PaymentSerializer(instance, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)
        try:
            with transaction.atomic():
                old_order = instance.order
                payment_log = Payments.objects.filter(order=new_order).first()

                if mode == "swap" and payment_log:
                    temp_val = 999999
                    payment_log.order = temp_val
                    payment_log.save()

                    instance.order = new_order
                    instance.save()

                    payment_log.order = old_order
                    payment_log.save()

                else:
                    if new_order > old_order:
                        Payments.objects.filter(
                            order__gte=new_order, order__lt=old_order
                        ).exclude(pk=instance.pk).update(order=F("order") + 1)
                    else:
                        Payments.objects.filter(
                            order__gt=old_order, order__lte=new_order
                        ).exclude(pk=instance.pk).update(F("order") - 1)
                    instance.order = new_order
                    instance.save()

                return Response(
                    {"message": "Reordered Succesfully"}, status=status.HTTP_200_OK
                )
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, pk):
        payment = get_object_or_404(Payments, pk=pk)
        try:
            with transaction.atomic():
                deleted_log = payment.order
                payment.delete()
                Payments.objects.filter(order__gt=deleted_log).update(order=F("order") - 1)
            
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
