import json

from rest_framework.exceptions import ValidationError
from django.http import JsonResponse

from .utils import get_payload

'''
Instructions for usage

1.add schema decorator for every function views
e.g.
@schema(method='GET', schema=schemata.user_get_schema)
@schema(method='POST', schema=schemata.user_post_schema)
@schema(method='PUT', schema=schemata.user_put_schema)
@schema(method='DELETE', schema=schemata.user_delete_schema)
def user(request):
    pass


2.define schemata structure
user_get_schema = {
    'properties': {
        'user_id': '',
        'name': '',
        'group_name': 'group__name'
    },
    'required': ['user_id', 'name'],
    'data_field': ['username'],
    'int_field': ['year_born'],
    'float_field': ['age'],
    'bool_field': ['is_staff'],
}

3.find the schemas in the ./schema_type.py file or create your own schemas

'''
pagination_chema = {
    'sort': '',
    'search': '',
    'per_page': '',
    'page': '',
    'fields': '',
    'data_field': '',
}

filter_schema = {
    'filtered': ''
}


def get_value(d, k):
    if '.' not in k:
        return d[k]
    else:
        v = d
        for _ in k.split('.'):
            v = v.get(_, {})
        return v if v else ''


def schema(method=None, schema=None):
    def decorator(func):
        def wrapped_view(request, **kwargs):
            query_args = schema.get('properties', {})
            mandatory_args = schema.get('required', {})

            # if filtered:
            #     schema.get('properties', {}).update(filter_schema)
            # if pagination:
            #     schema.get('properties', {}).update(pagination_chema)

            if 'params' in kwargs:
                params = kwargs.pop('params', None)
            elif request.method == "GET":
                params = get_payload(request.GET, query_args)
            elif request.method == 'POST' and request.META.get('CONTENT_TYPE', '').startswith('multipart/form-data'):
                params = request.POST.dict()
                params = {query_args[f]: f'{get_value(params, f)}' for f in query_args if f.split('.')[0] in params}
            else:  # elif request.method == "POST":
                params = json.loads(request.body)
                params = {query_args[f]: f'{get_value(params, f)}' for f in query_args if f.split('.')[0] in params}
                # params = {query_args[f]: f'{params[f]}' if isinstance(params[f], dict)
                # else params[f] for f in query_args if f in params}

            if method is None or request.method == method:
                if any(f not in params for f in mandatory_args):
                    return JsonResponse(
                        {'error': f'Missing required parameters: {", ".join([f for f in mandatory_args if f not in params])}'},
                        status=400)
            else:
                return JsonResponse(
                    {'error': f'Invalid method: {request.method}. Expected: {method}'}, status=405)

            for key in schema.get('bool_args', []):
                if key not in params:
                    continue
                params[key] = f'{params[key]}'.lower() == 'true'
            for key in schema.get('int_args', []):
                if key not in params:
                    continue
                params[key] = int(f'{params[key]}')
            for key in schema.get('float_args', []):
                if key not in params:
                    continue
                params[key] = float(f'{params[key]}')

            return func(request, params=params, **kwargs)

        return wrapped_view

    return decorator