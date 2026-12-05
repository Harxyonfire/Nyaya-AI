__version__ = "1.0.0"
import json, threading
from pathlib import Path
import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.core.window import Window
from kivy.utils import get_color_from_hex

Window.clearcolor = get_color_from_hex("#F4F7FB")
NAVY="#142B4A"; TEAL="#168A83"; WHITE="#FFFFFF"; INK="#17263C"; MUTED="#64748B"
DATA_FILE=Path(__file__).parent/"data"/"legal_data.json"
MODEL_NAME="gemini-3.8-flash"

def load_records():
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []

RECORDS=load_records()

def search_records(query, limit=5):
    terms=[t.lower() for t in query.split() if len(t)>2]
    found=[]
    for item in RECORDS:
        text=" ".join(str(item.get(k,"")) for k in ("title","act","section","keywords","text")).lower()
        score=sum(term in text for term in terms)
        if score: found.append((score,item))
    found.sort(key=lambda x:x[0], reverse=True)
    return [x[1] for x in found[:limit]]

def gemini_answer(key, question, matches):
    context="\n\n".join(
        f"Title: {m.get('title')}\nAct: {m.get('act')}\nSection: {m.get('section')}\nText: {m.get('text')}\nSource: {m.get('source_url')}"
        for m in matches
    ) or "No matching source found in the local project dataset."
    prompt=("You are Nyaya AI, an Indian legal information assistant for a student prototype. "
      "Use simple English. This is general information, not legal advice. Use supplied sources. "
      "Never invent Acts, sections, judgments, deadlines or procedures. If sources are insufficient, say so. "
      "Distinguish source text from explanation. Mention only source references actually supplied. "
      "Tell the user to verify current law and consult a qualified advocate for case-specific decisions.\n\n"
      f"RETRIEVED SOURCES:\n{context}\n\nQUESTION:\n{question}")
    url=f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL_NAME}:generateContent"
    r=requests.post(url, headers={"x-goog-api-key":key,"Content-Type":"application/json"},
        json={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.2,"maxOutputTokens":900}}, timeout=45)
    if r.status_code != 200:
        try: msg=r.json().get("error",{}).get("message",r.text)
        except Exception: msg=r.text
        raise RuntimeError(f"Gemini API error {r.status_code}: {str(msg)[:400]}")
    data=r.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]

def label(text, size=14, color=INK, height=65, markup=False):
    w=Label(text=text, markup=markup, color=get_color_from_hex(color), font_size=dp(size),
            halign="left", valign="middle", size_hint_y=None, height=dp(height))
    w.bind(size=lambda o,v:setattr(o,"text_size",(v[0]-dp(12),None)))
    return w

class NyayaRoot(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=dp(10), spacing=dp(7), **kwargs)
        self.api_key=""; self.pending_question=""; self.pending_matches=[]
        head=Label(text="[b]⚖ NYAYA AI[/b]\\n[size=11]INDIAN LEGAL INFORMATION ASSISTANT[/size]",
                   markup=True, color=get_color_from_hex(NAVY), size_hint_y=None, height=dp(58), halign="left")
        head.bind(size=lambda o,v:setattr(o,"text_size",v)); self.add_widget(head)
        nav=BoxLayout(size_hint_y=None,height=dp(44),spacing=dp(5))
        for title,screen in [("Chat","chat"),("Law Search","search"),("Guides","guides"),("Settings","settings")]:
            b=Button(text=title,background_normal="",background_color=get_color_from_hex(NAVY),font_size=dp(12))
            b.bind(on_release=lambda obj,s=screen:self.show(s)); nav.add_widget(b)
        self.add_widget(nav)
        self.sm=ScreenManager()
        self.sm.add_widget(self.chat_screen()); self.sm.add_widget(self.search_screen())
        self.sm.add_widget(self.guides_screen()); self.sm.add_widget(self.settings_screen())
        self.add_widget(self.sm)
        self.add_widget(label("Educational information only • Not a substitute for a qualified advocate",10,MUTED,28))

    def show(self, name): self.sm.current=name

    def chat_screen(self):
        s=Screen(name="chat"); root=BoxLayout(orientation="vertical",spacing=dp(7),padding=dp(3))
        root.add_widget(label("Ask your Indian law question",17,NAVY,38))
        scroll=ScrollView(); self.chatbox=BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(6),padding=dp(4))
        self.chatbox.bind(minimum_height=self.chatbox.setter("height")); scroll.add_widget(self.chatbox); root.add_widget(scroll)
        self.question=TextInput(hint_text="Example: How can I report UPI fraud?",multiline=True,size_hint_y=None,height=dp(76),padding=dp(9))
        root.add_widget(self.question)
        send=Button(text="Ask Nyaya AI",size_hint_y=None,height=dp(46),background_normal="",background_color=get_color_from_hex(TEAL))
        send.bind(on_release=self.send_question); root.add_widget(send); s.add_widget(root)
        self.add_message("Nyaya AI","Welcome. Add your Gemini API key in Settings to enable AI answers.")
        return s

    def add_message(self, who, text):
        card=BoxLayout(orientation="vertical",size_hint_y=None,padding=dp(8),spacing=dp(3))
        card.bind(minimum_height=card.setter("height"))
        card.add_widget(label(who,12,TEAL if who=="Nyaya AI" else NAVY,24))
        body=Label(text=text,color=get_color_from_hex(INK),halign="left",valign="top",size_hint_y=None)
        body.bind(width=lambda o,v:setattr(o,"text_size",(v-dp(8),None)))
        body.bind(texture_size=lambda o,v:setattr(o,"height",v[1]+dp(12)))
        card.add_widget(body); self.chatbox.add_widget(card)

    def send_question(self,*_):
        q=self.question.text.strip()
        if not q:return
        self.question.text=""; self.add_message("You",q)
        if not self.api_key:
            self.add_message("Nyaya AI","Please add your Gemini API key in Settings."); return
        self.pending_question=q; self.pending_matches=search_records(q)
        self.add_message("Nyaya AI","Searching sources and preparing an answer...")
        threading.Thread(target=self.ask_worker,daemon=True).start()

    def ask_worker(self):
        try:
            answer=gemini_answer(self.api_key,self.pending_question,self.pending_matches)
            if self.pending_matches:
                answer+="\n\nSources retrieved:\n"+"\n".join("- "+m.get("title","")+" — "+m.get("source_url","") for m in self.pending_matches)
            else: answer+="\n\nNo matching source was found in the local project dataset. Verify independently."
        except Exception as e: answer="AI service error: "+str(e)
        Clock.schedule_once(lambda dt:self.add_message("Nyaya AI",answer),0)

    def search_screen(self):
        s=Screen(name="search"); root=BoxLayout(orientation="vertical",spacing=dp(7),padding=dp(4))
        root.add_widget(label("Search Indian legal information",17,NAVY,40))
        self.search_input=TextInput(hint_text="Search topic, Act or keyword",multiline=False,size_hint_y=None,height=dp(48))
        root.add_widget(self.search_input)
        b=Button(text="Search",size_hint_y=None,height=dp(42),background_normal="",background_color=get_color_from_hex(TEAL))
        b.bind(on_release=self.run_search); root.add_widget(b)
        scroll=ScrollView(); self.results=BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(6))
        self.results.bind(minimum_height=self.results.setter("height")); scroll.add_widget(self.results); root.add_widget(scroll)
        s.add_widget(root); return s

    def run_search(self,*_):
        self.results.clear_widgets(); matches=search_records(self.search_input.text,10)
        if not matches:self.results.add_widget(label("No matching entry in the starter dataset. Add verified provisions from India Code.",13,MUTED,90))
        for m in matches:
            txt=f"{m.get('title','')}\\n{m.get('act','')} | {m.get('section','')}\\n\\n{m.get('text','')}\\n\\n{m.get('source_url','')}"
            self.results.add_widget(label(txt,12,INK,150))

    def guides_screen(self):
        s=Screen(name="guides"); root=BoxLayout(orientation="vertical",spacing=dp(8),padding=dp(8))
        root.add_widget(label("Official legal resources",17,NAVY,42))
        guides=[
          ("Cybercrime reporting","For online financial fraud, contact 1930 quickly, contact your bank and use the official portal.","https://www.cybercrime.gov.in/"),
          ("Consumer grievance","National Consumer Helpline provides consumer grievance assistance.","https://consumerhelpline.gov.in/"),
          ("Indian Central Acts","Search Central Acts and check amendments and commencement dates.","https://www.indiacode.nic.in/"),
          ("Legal aid","Information about legal services and legal aid eligibility.","https://nalsa.gov.in/")
        ]
        for t,d,u in guides: root.add_widget(label(f"{t}\\n{d}\\n{u}",13,INK,105))
        s.add_widget(root); return s

    def settings_screen(self):
        s=Screen(name="settings"); root=BoxLayout(orientation="vertical",spacing=dp(9),padding=dp(8))
        root.add_widget(label("AI configuration",17,NAVY,42))
        root.add_widget(label("Enter your Gemini API key. It stays in memory only and is not saved by this app.",13,MUTED,72))
        self.key_input=TextInput(hint_text="Gemini API key",password=True,multiline=False,size_hint_y=None,height=dp(48))
        root.add_widget(self.key_input)
        b=Button(text="Use API key",size_hint_y=None,height=dp(44),background_normal="",background_color=get_color_from_hex(TEAL))
        b.bind(on_release=self.save_key); root.add_widget(b)
        root.add_widget(label("Model: "+MODEL_NAME+"\\nInternet is required for AI answers.",13,MUTED,65))
        root.add_widget(label("Privacy: questions and retrieved text are sent to Google's Gemini API. Do not enter confidential personal or legal information.",12,MUTED,110))
        s.add_widget(root); return s

    def save_key(self,*_):
        self.api_key=self.key_input.text.strip(); self.key_input.text=""
        self.add_message("Nyaya AI","API key added for this session." if self.api_key else "No key entered.")
        self.show("chat")

class NyayaAIApp(App):
    title="Nyaya AI"
    def build(self): return NyayaRoot()

if __name__=="__main__": NyayaAIApp().run()
