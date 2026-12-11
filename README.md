# AI Resume & Job Matcher

مشروع لمحفظة أعمال هندسة الذكاء الاصطناعي. سيقارن محتوى السيرة الذاتية بصيغة PDF بوصف وظيفة ويعرض جوانب التوافق والفجوات.

## هيكل المشروع

- `app.py` نقطة دخول Streamlit.
- `src/` مكان وحدات قراءة ملفات PDF والمطابقة.
- `requirements.txt` اعتماديات Streamlit وPyMuPDF.
- `.gitignore` يستبعد البيئة الافتراضية والأسرار المحلية من Git.

## التشغيل على Windows

بعد توفر Python، شغّل من داخل مجلد المشروع في PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

يستدعي الأمران الأخيران مفسّر البيئة مباشرة، لذلك لا يلزم تفعيلها في PowerShell.

سيُختار مزوّد LLM بخطة مجانية عند تنفيذ المطابقة. في هذه المرحلة، تعرض الواجهة عنوان المشروع فقط.
