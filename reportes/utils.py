from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
import math

class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size' 
    max_page_size = 100  

    def get_paginated_response(self, data):
        total_pages = math.ceil(self.page.paginator.count / self.page.paginator.per_page)
        current_page = self.page.number

        return Response({
            "success": True,
            "count": self.page.paginator.count,
            "total_pages": total_pages,
            "current_page": current_page,
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "data": data
        })

class UtilsReportes:
    @staticmethod
    def formato_miles(valor):
        try:
            return "{:,}".format(int(valor)).replace(",", ".")
        except:
            return valor

    @staticmethod
    def formato_precio(valor):
        try:
            return "$ {:,}".format(int(round(float(valor)))).replace(",", ".")
        except:
            return valor
        
