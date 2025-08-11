from django import forms

from integration_utils.bitrix24.models import BitrixUserToken

user = BitrixUserToken.objects.filter(user__is_admin=True).first()
users = user.call_api_method('user.get',params={'FILTER':{'ACTIVE':'Y'}})['result']
users = ((user['ID'],user['NAME']) for user in users)

class CallForm(forms.Form):
    user_id = forms.ChoiceField(choices=users,required=False,label='Кому позвонить')
    duration = forms.IntegerField(min_value=0,label='Продолжительность звонка в секундах')