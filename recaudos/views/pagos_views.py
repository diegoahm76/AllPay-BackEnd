from rest_framework import generics
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from recaudos.models import Pagos
from recaudos.serializers.pagos_serializer import PagosSerializer

class PagosListCreateView(generics.GenericAPIView):
    queryset = Pagos.objects.all()
    serializer_class = PagosSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    def obtener_bancos_openpay(self, request):
        """
        Método para obtener los bancos de OpenPay.
        """
        # Aquí deberías implementar la lógica para obtener los bancos de OpenPay
        # y devolverlos en la respuesta.

        
        pass    

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)