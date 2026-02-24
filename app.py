import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
import random
import datetime

# 분리한 모듈 임포트
from config import COLORS
from data_manager import DataManager
from audio_handler import AudioHandler

class InterviewApp:
    def __init__(self, root):
        self.root = root
        self.root.title("면접 오답노트 & 트레이닝 (Auto Timer Ver)")
        self.root.geometry("1200x850")
        self.root.configure(bg=COLORS['bg'])

        # 핸들러 초기화
        self.db = DataManager()
        self.audio = AudioHandler()
        
        # 상태 변수
        self.questions = self.db.load_data()
        self.current_queue = []
        self.current_q_data = None
        self.is_answer_visible = False

        # 타이머 변수
        self.timer_running = False
        self.default_time = 60
        self.time_left = 60
        self.timer_id = None
        
        self.setup_ui()
        self.bind_shortcuts()
        
        self.update_category_list()
        if self.questions:
            self.start_session()
        else:
            self.show_empty_state()

    def setup_ui(self):
        # [레이아웃] 좌측: 컨트롤 / 우측: 메인
        left_frame = tk.Frame(self.root, bg=COLORS['bg'], width=280, padx=15, pady=15)
        left_frame.pack(side="left", fill="y")
        
        right_main_frame = tk.Frame(self.root, bg=COLORS['bg'], padx=20, pady=20)
        right_main_frame.pack(side="right", fill="both", expand=True)

        # [우측 하단] 네비게이션 및 숙련도
        self.bottom_control_frame = tk.Frame(right_main_frame, bg=COLORS['bg'], height=60)
        self.bottom_control_frame.pack(side="bottom", fill="x", pady=10)

        self.btn_frame_mastery = tk.Frame(self.bottom_control_frame, bg=COLORS['bg'])
        btn_perfect = tk.Button(self.btn_frame_mastery, text="😄 완벽함", bg="#B5EAD7", width=10, height=2, command=lambda: self.record_mastery("완벽함"))
        btn_perfect.pack(side="left", padx=5)
        btn_weak = tk.Button(self.btn_frame_mastery, text="🤔 부족함", bg="#FFF5BA", width=10, height=2, command=lambda: self.record_mastery("부족함"))
        btn_weak.pack(side="left", padx=5)
        btn_dontknow = tk.Button(self.btn_frame_mastery, text="😭 모름", bg="#FFB7B2", width=10, height=2, command=lambda: self.record_mastery("모름"))
        btn_dontknow.pack(side="left", padx=5)

        self.btn_next = tk.Button(self.bottom_control_frame, text="다음 문제 (Enter) ➡️", bg=COLORS['btn_primary'], font=("맑은 고딕", 12, "bold"), command=self.next_question)
        self.btn_next.pack(side="right")

        # [우측 상단] 카드 영역
        self.card_frame = tk.Frame(right_main_frame, bg=COLORS['card_bg'], bd=2, relief="groove")
        self.card_frame.pack(side="top", fill="both", expand=True)

        # 메타 정보
        meta_frame = tk.Frame(self.card_frame, bg=COLORS['card_bg'])
        meta_frame.pack(fill="x", padx=20, pady=10)
        self.lbl_card_category = tk.Label(meta_frame, text="Category", font=("맑은 고딕", 11), fg="#888", bg=COLORS['card_bg'])
        self.lbl_card_category.pack(side="left")
        self.lbl_prev_mastery = tk.Label(meta_frame, text="기록: -", font=("맑은 고딕", 11, "bold"), fg=COLORS['btn_accent'], bg=COLORS['card_bg'])
        self.lbl_prev_mastery.pack(side="right")

        # 질문 텍스트
        self.txt_question = tk.Text(self.card_frame, height=4, font=("맑은 고딕", 16, "bold"), bg=COLORS['card_bg'], relief="flat", wrap="word")
        self.txt_question.pack(fill="x", padx=30, pady=(5, 5))
        self.txt_question.tag_configure("center", justify='center')
        self.txt_question.configure(state="disabled")

        tk.Frame(self.card_frame, height=2, bg="#eee").pack(fill="x", padx=10, pady=5)

        # [녹음 영역] (항상 표시)
        self.voice_frame = tk.Frame(self.card_frame, bg=COLORS['card_bg'], pady=5, bd=1, relief="solid")
        self.voice_frame.pack(fill="x", padx=20, pady=10)

        v_left = tk.Frame(self.voice_frame, bg=COLORS['card_bg'])
        v_left.pack(side="left", fill="y", padx=10)
        
        tk.Label(v_left, text="🎤 스피킹 연습", font=("맑은 고딕", 10, "bold"), bg=COLORS['card_bg']).pack(anchor="w")
        self.btn_record_toggle = tk.Button(v_left, text="🔴 녹음 시작", bg=COLORS['btn_record'], width=15, command=self.toggle_recording)
        self.btn_record_toggle.pack(pady=5)
        self.lbl_rec_status = tk.Label(v_left, text="대기중", bg=COLORS['card_bg'], fg="#888", font=("맑은 고딕", 9))
        self.lbl_rec_status.pack()

        v_right = tk.Frame(self.voice_frame, bg=COLORS['card_bg'])
        v_right.pack(side="right", fill="both", expand=True, padx=(10, 10), pady=5)
        
        tk.Label(v_right, text="📂 녹음 기록 (최신순)", font=("맑은 고딕", 9), bg=COLORS['card_bg']).pack(anchor="w")
        
        list_scroll_frame = tk.Frame(v_right)
        list_scroll_frame.pack(fill="both", expand=True)
        
        self.rec_listbox = tk.Listbox(list_scroll_frame, height=3, selectmode=tk.SINGLE, font=("맑은 고딕", 9))
        self.rec_listbox.pack(side="left", fill="both", expand=True)
        
        rec_scroll = tk.Scrollbar(list_scroll_frame, command=self.rec_listbox.yview)
        rec_scroll.pack(side="right", fill="y")
        self.rec_listbox.config(yscrollcommand=rec_scroll.set)

        btn_rec_ctrl = tk.Frame(v_right, bg=COLORS['card_bg'])
        btn_rec_ctrl.pack(fill="x", pady=2)
        tk.Button(btn_rec_ctrl, text="▶ 재생", width=8, command=self.play_selected_record).pack(side="left", padx=2)
        tk.Button(btn_rec_ctrl, text="🗑 삭제", width=8, command=self.delete_selected_record).pack(side="left", padx=2)

        # 정답 확인 버튼
        self.btn_reveal = tk.Button(self.card_frame, text="⬇️ 정답 확인 (Space) ⬇️", font=("맑은 고딕", 12), bg=COLORS['btn_secondary'], command=self.reveal_answer, relief="flat", pady=10)
        self.btn_reveal.pack(fill="x", padx=50, pady=(10, 10))

        # 정답 텍스트 (숨김)
        self.txt_answer = scrolledtext.ScrolledText(self.card_frame, font=("맑은 고딕", 12), bg=COLORS['card_bg'], relief="flat", wrap="word")

        # [좌측] 컨트롤 패널
        tk.Label(left_frame, text="📂 카테고리", bg=COLORS['bg'], font=("맑은 고딕", 12, "bold")).pack(anchor="w")
        self.category_var = tk.StringVar(value="전체")
        self.combo_category = ttk.Combobox(left_frame, textvariable=self.category_var, state="readonly")
        self.combo_category.pack(fill="x", pady=5)
        self.combo_category.bind("<<ComboboxSelected>>", self.reset_session)

        tk.Button(left_frame, text="➕ 문제 추가", bg=COLORS['btn_primary'], command=self.add_question_window).pack(fill="x", pady=5)
        tk.Button(left_frame, text="⚙️ 문제 관리", bg=COLORS['btn_secondary'], command=self.manage_questions_window).pack(fill="x", pady=5)
        
        tk.Frame(left_frame, height=2, bg="#ddd").pack(fill="x", pady=15)

        tk.Label(left_frame, text="⏱️ 타이머 (초)", bg=COLORS['bg']).pack(anchor="w")
        timer_set_frame = tk.Frame(left_frame, bg=COLORS['bg'])
        timer_set_frame.pack(fill="x", pady=5)
        self.entry_timer = tk.Entry(timer_set_frame, width=5)
        self.entry_timer.insert(0, "60")
        self.entry_timer.pack(side="left", padx=5)
        tk.Button(timer_set_frame, text="설정", command=self.set_timer_val, font=("맑은 고딕", 8)).pack(side="left")

        self.lbl_timer_display = tk.Label(left_frame, text="01:00", font=("Arial", 26, "bold"), bg=COLORS['bg'], fg=COLORS['text'])
        self.lbl_timer_display.pack(pady=10)

        timer_btn_frame = tk.Frame(left_frame, bg=COLORS['bg'])
        timer_btn_frame.pack(fill="x")
        timer_btn_frame.columnconfigure(0, weight=1)
        timer_btn_frame.columnconfigure(1, weight=1)
        timer_btn_frame.columnconfigure(2, weight=1)
        
        tk.Button(timer_btn_frame, text="▶", bg=COLORS['highlight'], command=self.start_timer).grid(row=0, column=0, sticky="ew")
        tk.Button(timer_btn_frame, text="||", bg=COLORS['btn_accent'], command=self.stop_timer).grid(row=0, column=1, sticky="ew")
        tk.Button(timer_btn_frame, text="↻", bg=COLORS['btn_reset'], command=self.reset_timer).grid(row=0, column=2, sticky="ew")

        tk.Label(left_frame, text="\n📊 진행 상황", bg=COLORS['bg']).pack(anchor="w")
        self.lbl_progress = tk.Label(left_frame, text="0 / 0", bg=COLORS['bg'], font=("맑은 고딕", 10))
        self.lbl_progress.pack(pady=5)

    def bind_shortcuts(self):
        self.root.bind('<space>', lambda e: self.reveal_answer())
        self.root.bind('<Return>', lambda e: self.next_question())
        self.root.bind('<Right>', lambda e: self.next_question())

    # --- 로직 연결 ---
    def update_category_list(self):
        current = self.category_var.get()
        categories = sorted(list(set([q.get('category', '기타') for q in self.questions])))
        categories.insert(0, "전체")
        self.combo_category['values'] = categories
        if current in categories:
            self.category_var.set(current)
        else:
            self.combo_category.current(0)

    def reset_session(self, event=None):
        selected_cat = self.category_var.get()
        if selected_cat == "전체":
            target_list = self.questions
        else:
            target_list = [q for q in self.questions if q.get('category') == selected_cat]
        self.current_queue = target_list.copy()
        random.shuffle(self.current_queue)
        self.next_question()

    def start_session(self):
        self.reset_session()

    def update_progress(self):
        cat = self.category_var.get()
        if cat == "전체":
            total = len(self.questions)
        else:
            total = len([q for q in self.questions if q['category'] == cat])
        if total == 0:
            self.lbl_progress.config(text="0 / 0")
            return
        remain = len(self.current_queue)
        current = total - remain
        self.lbl_progress.config(text=f"{current} / {total}")

    def next_question(self):
        if self.audio.is_recording:
            self.toggle_recording()
        self.is_answer_visible = False
        self.txt_answer.pack_forget()
        self.btn_frame_mastery.pack_forget()
        self.btn_reveal.pack(fill="x", padx=50, pady=(10, 10))
        
        self.stop_timer()
        self.reset_timer()

        if not self.current_queue:
            if not self.questions:
                self.show_empty_state()
                return
            if messagebox.askyesno("완료", "모든 문제를 순회했습니다. 다시 시작할까요?"):
                self.reset_session()
            return

        self.current_q_data = self.current_queue.pop(0)
        self.display_question()
        self.update_progress()
        self.update_recording_list_ui()

    def display_question(self):
        q = self.current_q_data
        self.lbl_card_category.config(text=f"[{q.get('category', '기타')}]")
        self.lbl_prev_mastery.config(text=f"기록: {q.get('mastery', '없음')}")
        
        self.txt_question.configure(state="normal")
        self.txt_question.delete("1.0", tk.END)
        self.txt_question.insert("1.0", q.get('question', ''))
        self.txt_question.tag_add("center", "1.0", "end")
        self.txt_question.configure(state="disabled")

        self.txt_answer.configure(state="normal")
        self.txt_answer.delete("1.0", tk.END)
        self.txt_answer.insert("1.0", q.get('answer', ''))
        self.txt_answer.configure(state="disabled")

    def show_empty_state(self):
        self.txt_question.configure(state="normal")
        self.txt_question.delete("1.0", tk.END)
        self.txt_question.insert("1.0", "문제를 추가해주세요.")
        self.txt_question.configure(state="disabled")

    def reveal_answer(self):
        if self.is_answer_visible or not self.current_q_data: return
        self.is_answer_visible = True
        self.btn_reveal.pack_forget()
        self.txt_answer.pack(fill="both", expand=True, padx=30, pady=10)
        self.btn_frame_mastery.pack(side="left")
        self.stop_timer()

    def record_mastery(self, status):
        if self.current_q_data:
            self.current_q_data['mastery'] = status
            self.db.save_data(self.questions)
            self.next_question()

    # --- 녹음 로직 (수정됨) ---
    def toggle_recording(self):
        if not self.audio.is_recording:
            # 녹음 시작
            self.audio.start_recording()
            self.btn_record_toggle.config(text="⏹ 녹음 중지", bg=COLORS['btn_recording'])
            self.lbl_rec_status.config(text="녹음 중... (잡음제거 ON)", fg="red")
            
            # [수정] 타이머 자동 시작
            self.reset_timer()
            self.start_timer()
        else:
            # 녹음 중지
            filename, timestamp = self.audio.stop_recording(self.current_q_data['id'])
            self.btn_record_toggle.config(text="🔴 녹음 시작", bg=COLORS['btn_record'])
            self.lbl_rec_status.config(text="저장됨", fg="#888")
            
            # 타이머 자동 정지
            self.stop_timer()
            
            if 'recordings' not in self.current_q_data:
                self.current_q_data['recordings'] = []
            self.current_q_data['recordings'].insert(0, {'file': filename, 'date': timestamp})
            self.db.save_data(self.questions)
            self.update_recording_list_ui()

    def update_recording_list_ui(self):
        self.rec_listbox.delete(0, tk.END)
        if not self.current_q_data: return
        recs = self.current_q_data.get('recordings', [])
        for r in recs:
            self.rec_listbox.insert(tk.END, f"[{r['date']}] {r['file']}")

    def play_selected_record(self):
        sel = self.rec_listbox.curselection()
        if not sel: return
        self.audio.play_audio(self.current_q_data['recordings'][sel[0]]['file'])

    def delete_selected_record(self):
        sel = self.rec_listbox.curselection()
        if not sel: return
        idx = sel[0]
        if messagebox.askyesno("삭제", "녹음 파일을 삭제하시겠습니까?"):
            rec = self.current_q_data['recordings'][idx]
            if self.audio.delete_file(rec['file']):
                del self.current_q_data['recordings'][idx]
                self.db.save_data(self.questions)
                self.update_recording_list_ui()
            else:
                messagebox.showerror("오류", "파일 삭제 실패")

    # --- 타이머 로직 ---
    def set_timer_val(self):
        try:
            t = int(self.entry_timer.get())
            self.default_time = t
            self.reset_timer()
        except: pass

    def reset_timer(self):
        self.stop_timer()
        self.time_left = self.default_time
        self.update_timer_display()
        self.lbl_timer_display.config(fg=COLORS['text'])

    def update_timer_display(self):
        mins, secs = divmod(self.time_left, 60)
        self.lbl_timer_display.config(text=f"{mins:02d}:{secs:02d}")

    def start_timer(self):
        if not self.timer_running:
            self.timer_running = True
            self.run_timer()

    def stop_timer(self):
        self.timer_running = False
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

    def run_timer(self):
        if self.timer_running and self.time_left > 0:
            self.time_left -= 1
            self.update_timer_display()
            self.timer_id = self.root.after(1000, self.run_timer)
        elif self.time_left == 0:
            self.timer_running = False
            self.lbl_timer_display.config(fg="red")

    # --- 팝업: 추가 ---
    def add_question_window(self):
        win = tk.Toplevel(self.root)
        win.title("문제 추가")
        win.geometry("450x550")
        
        tk.Label(win, text="카테고리").pack(pady=5)
        cat_entry = tk.Entry(win)
        cat_entry.pack(fill="x", padx=20)
        curr = self.category_var.get()
        if curr != "전체": cat_entry.insert(0, curr)

        tk.Label(win, text="질문").pack(pady=5)
        q_text = tk.Text(win, height=4)
        q_text.pack(fill="x", padx=20)

        tk.Label(win, text="정답").pack(pady=5)
        a_text = tk.Text(win, height=10)
        a_text.pack(fill="both", expand=True, padx=20)

        def save():
            cat = cat_entry.get().strip()
            q = q_text.get("1.0", tk.END).strip()
            a = a_text.get("1.0", tk.END).strip()
            if not cat or not q: return
            
            new_item = {
                "id": datetime.datetime.now().strftime("%Y%m%d%H%M%S"),
                "category": cat,
                "question": q,
                "answer": a,
                "mastery": "없음",
                "recordings": []
            }
            self.questions.append(new_item)
            self.db.save_data(self.questions)
            self.update_category_list()
            messagebox.showinfo("저장", "추가되었습니다.")
            win.destroy()
            if not self.current_q_data: self.reset_session()

        tk.Button(win, text="저장", bg=COLORS['btn_primary'], command=save).pack(pady=20, fill="x", padx=20)

    # --- 팝업: 관리 ---
    def manage_questions_window(self):
        win = tk.Toplevel(self.root)
        win.title("문제 관리")
        win.geometry("900x500")

        paned = tk.PanedWindow(win, orient=tk.HORIZONTAL)
        paned.pack(fill="both", expand=True, padx=10, pady=10)

        frame_list = tk.Frame(paned)
        paned.add(frame_list, width=400)
        listbox = tk.Listbox(frame_list, width=30)
        listbox.pack(side="left", fill="both", expand=True)
        scrollbar = tk.Scrollbar(frame_list, orient="vertical", command=listbox.yview)
        scrollbar.pack(side="right", fill="y")
        listbox.config(yscrollcommand=scrollbar.set)

        frame_edit = tk.Frame(paned, padx=10)
        paned.add(frame_edit)

        tk.Label(frame_edit, text="카테고리").pack(anchor="w")
        e_cat = tk.Entry(frame_edit)
        e_cat.pack(fill="x", pady=(0, 10))
        tk.Label(frame_edit, text="질문").pack(anchor="w")
        t_q = tk.Text(frame_edit, height=4)
        t_q.pack(fill="x", pady=(0, 10))
        tk.Label(frame_edit, text="정답").pack(anchor="w")
        t_a = tk.Text(frame_edit, height=10)
        t_a.pack(fill="both", expand=True, pady=(0, 10))

        self.selected_edit_idx = None

        def load_selected_to_edit(event):
            selection = listbox.curselection()
            if not selection: return
            idx = selection[0]
            self.selected_edit_idx = idx
            q_data = self.questions[idx]
            e_cat.delete(0, tk.END)
            e_cat.insert(0, q_data['category'])
            t_q.delete("1.0", tk.END)
            t_q.insert("1.0", q_data['question'])
            t_a.delete("1.0", tk.END)
            t_a.insert("1.0", q_data['answer'])

        listbox.bind("<<ListboxSelect>>", load_selected_to_edit)

        def refresh_list():
            listbox.delete(0, tk.END)
            for q in self.questions:
                listbox.insert(tk.END, f"[{q['category']}] {q['question'][:20]}...")
        refresh_list()

        btn_box = tk.Frame(frame_edit)
        btn_box.pack(fill="x")

        def update_item():
            if self.selected_edit_idx is None: return
            self.questions[self.selected_edit_idx]['category'] = e_cat.get().strip()
            self.questions[self.selected_edit_idx]['question'] = t_q.get("1.0", tk.END).strip()
            self.questions[self.selected_edit_idx]['answer'] = t_a.get("1.0", tk.END).strip()
            self.db.save_data(self.questions)
            refresh_list()
            self.update_category_list()
            messagebox.showinfo("수정", "수정되었습니다.")
            self.reset_session()

        def delete_item():
            if self.selected_edit_idx is None: return
            if messagebox.askyesno("삭제", "정말 삭제하시겠습니까?"):
                del self.questions[self.selected_edit_idx]
                self.db.save_data(self.questions)
                self.selected_edit_idx = None
                e_cat.delete(0, tk.END)
                t_q.delete("1.0", tk.END)
                t_a.delete("1.0", tk.END)
                refresh_list()
                self.update_category_list()
                self.reset_session()

        tk.Button(btn_box, text="💾 수정 저장", bg=COLORS['btn_primary'], command=update_item).pack(side="left", fill="x", expand=True, padx=2)
        tk.Button(btn_box, text="🗑️ 삭제", bg=COLORS['btn_accent'], command=delete_item).pack(side="left", fill="x", expand=True, padx=2)