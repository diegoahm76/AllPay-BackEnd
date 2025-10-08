from rest_framework import serializers
from recaudos.models.recaudos_models import Siesa


class SiesaSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo Siesa
    """
    
    class Meta:
        model = Siesa
        fields = '__all__'
        
    def validate_descripcion(self, value):
        """
        Validar que la descripción no esté vacía
        """
        if not value or not value.strip():
            raise serializers.ValidationError("La descripción es requerida")
        return value.strip()
    
    def validate_auxiliar(self, value):
        """
        Validar formato del auxiliar
        """
        if not value or not value.strip():
            raise serializers.ValidationError("El auxiliar es requerido")
        return value.strip()
    
    def validate_compania(self, value):
        """
        Validar formato de la compañía
        """
        if not value or not value.strip():
            raise serializers.ValidationError("La compañía es requerida")
        return value.strip()
    
    def validate_centro(self, value):
        """
        Validar formato del centro
        """
        if not value or not value.strip():
            raise serializers.ValidationError("El centro es requerido")
        return value.strip()
    
    def validate_sucursal(self, value):
        """
        Validar formato de la sucursal
        """
        if not value or not value.strip():
            raise serializers.ValidationError("La sucursal es requerida")
        return value.strip()


class SiesaCreateSerializer(SiesaSerializer):
    """
    Serializer específico para crear registros de Siesa
    """
    
    def validate(self, attrs):
        """
        Validaciones adicionales para la creación
        """
        # Verificar que no exista otro registro con la misma descripción
        if Siesa.objects.filter(descripcion__iexact=attrs.get('descripcion', '')).exists():
            raise serializers.ValidationError(
                {"descripcion": "Ya existe un registro con esta descripción"}
            )
        
        return attrs


class SiesaUpdateSerializer(SiesaSerializer):
    """
    Serializer específico para actualizar registros de Siesa
    """
    
    def validate(self, attrs):
        """
        Validaciones adicionales para la actualización
        """
        # Verificar que no exista otro registro con la misma descripción (excluyendo el actual)
        descripcion = attrs.get('descripcion')
        if descripcion:
            existing_siesa = Siesa.objects.filter(
                descripcion__iexact=descripcion
            ).exclude(id=self.instance.id)
            
            if existing_siesa.exists():
                raise serializers.ValidationError(
                    {"descripcion": "Ya existe un registro con esta descripción"}
                )
        
        return attrs


class SiesaListSerializer(serializers.ModelSerializer):
    """
    Serializer optimizado para listar registros de Siesa
    """
    
    class Meta:
        model = Siesa
        fields = ['id', 'descripcion', 'auxiliar', 'compania', 'centro', 'unidad', 'sucursal', 'tipo_documento']
