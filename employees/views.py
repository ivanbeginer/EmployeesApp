import random
from datetime import timedelta
from django.utils import timezone

from django.shortcuts import render, redirect

from employees.forms import CallForm
from integration_utils.bitrix24.bitrix_user_auth.main_auth import main_auth
from integration_utils.bitrix24.models import BitrixUserToken


# Create your views here.






def recursion_struct(departments, department_id):
    def recursive(current_id,headers):
        department = departments.get(str(current_id))

        header = department.get('UF_HEAD')
        headers.append(header)
        parent = department.get('PARENT')
        if parent is None:
            return headers

        return recursive(parent, headers)
    return recursive(department_id,[])


calls = ['+79841234354','+79213223456','+79008765566']

def number_generator():
    return '+79'+''.join([str(random.randint(0,9)) for _ in range(9)])

def calls_count(token,users):
    users_and_calls = {}
    calls = token.call_api_method('voximplant.statistic.get', params={'FILTER': {'>CALL_DURATION': 60, 'CALL_TYPE': '1','>CALL_START_DATE': (timezone.now() - timedelta(hours=24)).isoformat()}})['result']
    for call in calls:
        users_and_calls.setdefault(call['PORTAL_USER_ID'], []).append(call)
    for user_data in users.values():
        for user_id, calls_list in users_and_calls.items():
            if user_data['ID'] == user_id:
                user_data['calls_count'] = len(calls_list)

@main_auth(on_cookies=True)
def telephony(request):
    user = request.bitrix_user_token
    form = CallForm(request.POST)
    if request.method=='POST':
        if form.is_valid():
            data = form.cleaned_data
            reg = user.call_api_method('telephony.externalcall.register',params={'USER_ID':data['user_id'],'PHONE_NUMBER':number_generator(),'TYPE':1})['result']
            reg = user.call_api_method('telephony.externalcall.finish',params={'CALL_ID':reg['CALL_ID'],'USER_ID':data['user_id'],'DURATION':data['duration']})['result']

            return redirect('get_employees_info')
    return render(request,'call.html',locals())
@main_auth(on_cookies=True)
def get_employee_info(request):
    user = request.bitrix_user_token
    users = user.call_api_method('user.get', params={'FILTER': 'ACTIVE', 'sort': 'ID', 'order': 'ASC'})['result']
    users = {user['ID']: user for user in users}

    calls_count(user, users)

    departments = user.call_api_method('department.get', params={'sort': ['ID'], 'order': 'ASC'})['result']
    departments = {department['ID']: department for department in departments}
    departments_and_users = {}
    for user in users.values():
        for department_id in user['UF_DEPARTMENT']:
            departments_and_users[department_id] = departments_and_users.get(department_id, []) + [user]

    context = []
    for department_id, employee in departments_and_users.items():
        header_ids = recursion_struct(departments, department_id)
        employees_with_headers = []
        for emp in employee:
            personal_headers = [users[id_]['NAME'] for id_ in header_ids if id_ != emp['ID']]
            employees_with_headers.append({
                **emp,
                'personal_headers': personal_headers[::-1]
            })

        context.append({
            'department_ID': department_id,
            'employee': employees_with_headers,
        })

    return render(request,'employees.html',{'context':context})


