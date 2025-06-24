from rest_framework import generics
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from recaudos.models.recaudos_models import Pagos
from recaudos.serializers.pagos_serializer import ObtenerPagosSerializer, PagosSerializer
from recaudos.models.recaudos_models import LiquidacionesFacturaUnica

class PagosWebhookView(generics.GenericAPIView):
    queryset = Pagos.objects.all()
    serializer_class = PagosSerializer
    #permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def actualizar_estado_facturas(self, liquidacion):
        facturas = liquidacion.faturaunica_set.all()
        for factura in facturas:
            factura.estado_factura = 'PA'
            factura.save()

    def post(self, request):
        data = request.data
        print(data)
        data_in = {}
        if data.get('type') =='verification':
            return Response({'details': 'Webhook de verificación recibido'}, status=status.HTTP_200_OK)
        
        pago = self.get_queryset().filter(id_liquidacion_pago__nro_doc_pago=data.get('transaction').get('order_id')).first()
        liquidacion = LiquidacionesFacturaUnica.objects.filter(nro_doc_pago=data.get('transaction').get('order_id')).first()

        match(data.get('type')):
            case 'charge.created':
                print(pago)
                print(liquidacion)
                data_in['cod_pago_realizado'] = data.get('transaction').get('id')
                data_in['cod_estado_pago'] = 'PE'
                data_in['id_liquidacion_pago'] = liquidacion.id_liq_factura_unica
                data_in['cod_medio_pago'] = 'bank_account'
                data_in['fecha_estado_pago'] = data.get('event_date')
                data_in['nombres_persona_paga'] = data.get('transaction').get('customer').get('name')
                data_in['apellidos_persona_paga'] = data.get('transaction').get('customer').get('last_name')
                data_in['email_persona_paga'] = data.get('transaction').get('customer').get('email')
                data_in['nro_celular_persona_paga'] = data.get('transaction').get('customer').get('phone')
                
                # Extraer el bankCode del payload
                capture_info = data.get('transaction', {}).get('capture', {})
                if capture_info and capture_info.get('bankCode'):
                    data_in['bank_code'] = capture_info.get('bankCode')
                
                if not pago:
                    serializer = self.serializer_class(data=data_in)
                    serializer.is_valid(raise_exception=True)
                    serializer.save()
                    return Response(serializer.data, status=status.HTTP_201_CREATED)
                else:
                    serializer = self.serializer_class(pago, data=data_in, partial=True)
                    serializer.is_valid(raise_exception=True)
                    serializer.save()
                    return Response(serializer.data, status=status.HTTP_200_OK)


            case 'charge.cancelled':
                data_in['cod_estado_pago'] = 'CA'
                data_in['fecha_estado_pago'] = data.get('event_date')
            case 'charge.failed':
                data_in['cod_estado_pago'] = 'FA'
                data_in['fecha_estado_pago'] = data.get('event_date')
            case 'charge.succeeded':
                data_in['cod_estado_pago'] = 'AP'
                data_in['fecha_estado_pago'] = data.get('event_date')
                data_in['valor_pagado'] = data.get('transaction').get('amount')
                data_in['fecha_pago'] = data.get('event_date')
                liquidacion.cod_estado = 'P'
                liquidacion.save()
                if liquidacion:
                    self.actualizar_estado_facturas(liquidacion)

            case _:
                return Response({'details': 'Tipo de pago no válido o webhook ya verificado'}, status=status.HTTP_400_BAD_REQUEST)
            
        serializer = self.serializer_class(pago, data=data_in, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
    

class PagosListView(generics.ListAPIView):
    serializer_class = ObtenerPagosSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        id_liquidacion_pago = request.query_params.get('id_liquidacion_pago')
        cod_pago_realizado = request.query_params.get('cod_pago_realizado')
        queryset = Pagos.objects.all()
        if cod_pago_realizado:
            queryset = queryset.filter(cod_pago_realizado=cod_pago_realizado)
        if id_liquidacion_pago:
            queryset = queryset.filter(id_liquidacion_pago=id_liquidacion_pago)

        if queryset.count() > 0:
            queryset = queryset.last()  # Obtener el último pago si hay varios

        if not queryset:
            return Response({'detail': 'No se encontraron pagos.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = self.get_serializer(queryset)
        return Response(serializer.data, status=status.HTTP_200_OK)

