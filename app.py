import streamlit as st
import pandas as pd
import sqlite3

# إعدادات الصفحة والواجهة العربية
st.set_page_config(page_title="نظام إدارة الأعمال والإنتاجية", layout="wide", initial_sidebar_state="expanded")

# الاتصال بقاعدة البيانات وإنشاء الجداول تلقائياً
conn = sqlite3.connect("tasks_sys.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT,
    role TEXT
)''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER,
    title TEXT,
    inputs TEXT,
    status TEXT,
    results TEXT,
    FOREIGN KEY(employee_id) REFERENCES users(id)
)''')

# تم تصحيح الإغلاق هنا في السطر القادم ليكون بالثلاث قتبات بشكل سليم
cursor.execute('''
CREATE TABLE IF NOT EXISTS productivity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER,
    period TEXT,
    rate REAL,
    notes TEXT,
    FOREIGN KEY(employee_id) REFERENCES users(id)
)''')
conn.commit()

# إنشاء الحسابات الافتراضية عند التشغيل لأول مرة
cursor.execute("SELECT COUNT(*) FROM users")
if cursor.fetchone()[0] == 0:
    cursor.execute("INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'مسؤول')")
    cursor.execute("INSERT INTO users (username, password, role) VALUES ('ahmed', '123', 'موظف')")
    cursor.execute("INSERT INTO users (username, password, role) VALUES ('salim', '123', 'موظف')")
    conn.commit()

def login_user(username, password):
    cursor.execute("SELECT id, username, role FROM users WHERE username=? AND password=?", (username, password))
    return cursor.fetchone()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.username = ""
    st.session_state.role = ""

# واجهة تسجيل الدخول
if not st.session_state.logged_in:
    st.markdown("<h2 style='text-align: center; color: #1E3A8A;'>تسجيل الدخول إلى النظام</h2>", unsafe_index=True)
    with st.form("login_form"):
        username = st.text_input("اسم المستخدم")
        password = st.text_input("كلمة المرور", type="password")
        submit = st.form_submit_button("دخول")
        if submit:
            user = login_user(username, password)
            if user:
                st.session_state.logged_in = True
                st.session_state.user_id = user[0]
                st.session_state.username = user[1]
                st.session_state.role = user[2]
                st.rerun()
            else:
                st.error("اسم المستخدم أو كلمة المرور غير صحيحة")
else:
    # القائمة الجانبية وخيار تسجيل الخروج
    st.sidebar.markdown(f"### المستخدم: **{st.session_state.username}**")
    st.sidebar.markdown(f"الصلاحية: `{st.session_state.role}`")
    if st.sidebar.button("تسجيل الخروج"):
        st.session_state.logged_in = False
        st.session_state.user_id = None
        st.session_state.username = ""
        st.session_state.role = ""
        st.rerun()

    # --- لوحة تحكم المسؤول ---
    if st.session_state.role == "مسؤول":
        st.title("💼 لوحة تحكم المسؤول - إدارة الأعمال والإنتاجية")
        tab1, tab2, tab3, tab4 = st.tabs(["➕ توزيع المهام", "📊 متابعة الأعمال والنتائج", "📈 رصد معدلات الإنتاجية", "👥 إدارة الموظفين"])
        
        with tab1:
            st.subheader("إسناد عمل جديد لموظف")
            employees = pd.read_sql_query("SELECT id, username FROM users WHERE role='موظف'", conn)
            if not employees.empty:
                emp_options = {row['username']: row['id'] for index, row in employees.iterrows()}
                selected_emp = st.selectbox("اختر الموظف المسؤول:", list(emp_options.keys()), key="task_emp")
                task_title = st.text_input("عنوان العمل / المهمة:")
                task_inputs = st.text_area("المعطيات والبيانات المسندة للموظف:")
                if st.button("إرسال العمل"):
                    if task_title and task_inputs:
                        cursor.execute("INSERT INTO tasks (employee_id, title, inputs, status, results) VALUES (?, ?, ?, 'قيد الانتظار', '')", 
                                       (emp_options[selected_emp], task_title, task_inputs))
                        conn.commit()
                        st.success(f"تم إسناد المهمة بنجاح إلى {selected_emp}")
                    else:
                        st.warning("الرجاء ملء جميع الحقول")

        with tab2:
            st.subheader("تحديث نتائج الأعمال الحالية")
            query = """
            SELECT tasks.id, users.username as 'الموظف', tasks.title as 'المهمة', 
            tasks.inputs as 'المعطيات', tasks.status as 'الحالة', tasks.results as 'النتائج'
            FROM tasks JOIN users ON tasks.employee_id = users.id
            """
            tasks_df = pd.read_sql_query(query, conn)
            if not tasks_df.empty:
                st.dataframe(tasks_df, use_container_width=True)
                st.markdown("---")
                task_to_edit = st.selectbox("اختر رقم المهمة للتعديل (ID):", tasks_df['id'].tolist())
                current_task = tasks_df[tasks_df['id'] == task_to_edit].iloc[0]
                new_status = st.selectbox("تحديث الحالة:", ["قيد الانتظار", "قيد التنفيذ", "مكتمل", "معلق"], index=["قيد الانتظار", "قيد التنفيذ", "مكتمل", "معلق"].index(current_task['الحالة']))
                new_results = st.text_area("نتائج العمل والتقييم:", value=current_task['النتائج'])
                if st.button("تحديث النتيجة والحالة"):
                    cursor.execute("UPDATE tasks SET status=?, results=? WHERE id=?", (new_status, new_results, task_to_edit))
                    conn.commit()
                    st.success("تم تحديث البيانات بنجاح!")
                    st.rerun()
            else:
                st.info("لا توجد أعمال موزعة حالياً.")

        with tab3:
            st.subheader("رصد وتقييم معدل إنتاج الموظفين")
            employees = pd.read_sql_query("SELECT id, username FROM users WHERE role='موظف'", conn)
            if not employees.empty:
                emp_options_prod = {row['username']: row['id'] for index, row in employees.iterrows()}
                col1, col2, col3 = st.columns(3)
                with col1:
                    prod_emp = st.selectbox("اختر الموظف:", list(emp_options_prod.keys()), key="prod_emp")
                with col2:
                    prod_period = st.text_input("الفترة الزمنية (مثال: مايو 2026):")
                with col3:
                    prod_rate = st.number_input("معدل الإنتاج (%) :", min_value=0.0, max_value=100.0, value=100.0, step=1.0)
                prod_notes = st.text_area("ملحوظات وتوصيات حول الإنتاجية لهذه الفترة:")
                if st.button("حفظ معدل الإنتاجية"):
                    if prod_period:
                        cursor.execute("INSERT INTO productivity (employee_id, period, rate, notes) VALUES (?, ?, ?, ?)",
                                       (emp_options_prod[prod_emp], prod_period, prod_rate, prod_notes))
                        conn.commit()
                        st.success(f"تم تسجيل إنتاجية {prod_emp} لفترة {prod_period}")
                    else:
                        st.error("الرجاء تحديد الفترة الزمنية")
                st.markdown("---")
                prod_query = "SELECT productivity.id, users.username as 'الموظف', productivity.period as 'الفترة', productivity.rate as 'معدل الإنتاج (%)', productivity.notes as 'ملاحظات التقييم' FROM productivity JOIN users ON productivity.employee_id = users.id"
                prod_df = pd.read_sql_query(prod_query, conn)
                if not prod_df.empty:
                    st.dataframe(prod_df, use_container_width=True)

        with tab4:
            st.subheader("إضافة موظف جديد للنظام")
            new_user = st.text_input("اسم مستخدم جديد:")
            new_pass = st.text_input("كلمة مرور للموظف:", type="password")
            if st.button("إنشاء حساب الموظف"):
                if new_user and new_pass:
                    try:
                        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, 'موظف')", (new_user, new_pass))
                        conn.commit()
                        st.success(f"تم إضافة الموظف {new_user} بنجاح.")
                    except sqlite3.IntegrityError:
                        st.error("اسم المستخدم موجود مسبقاً.")

    # --- واجهة الموظف ---
    elif st.session_state.role == "موظف":
        st.title(f"🙋‍♂️ أهلاً بك يا {st.session_state.username}")
        emp_tab1, emp_tab2 = st.tabs(["📌 مهامي الحالية", "📈 معدل إنتاجيتي وتقييمي"])
        
        with emp_tab1:
            query = "SELECT id, title as 'عنوان العمل', inputs as 'المعطيات والبيانات', status as 'الحالة', results as 'النتائج' FROM tasks WHERE employee_id=?"
            my_tasks = pd.read_sql_query(query, conn, params=(st.session_state.user_id,))
            if not my_tasks.empty:
                for index, row in my_tasks.iterrows():
                    with st.expander(f"📋 عمل: {row['عنوان العمل']} | الحالة: ({row['الحالة']})"):
                        st.markdown("**📥 المعطيات الموفرة لك:**")
                        st.info(row['المعطيات والبيانات'])
                        st.markdown("**🏆 نتائج العمل وملحوظات المسؤول:**")
                        st.success(row['النتائج'] if row['النتائج'] else "قيد المراجعة والتدقيق")
                        
                        emp_status_update = st.selectbox("تحديث حالتك للمسؤول:", ["قيد الانتظار", "قيد التنفيذ"], key=f"status_{row['id']}")
                        if st.button("تحديث حالتي", key=f"btn_{row['id']}"):
                            cursor.execute("UPDATE tasks SET status=? WHERE id=?", (emp_status_update, row['id']))
                            conn.commit()
                            st.success("تم تحديث الحالة بنجاح.")
                            st.rerun()
            else:
                st.info("لا توجد مهام مسندة إليك حالياً.")
                
        with emp_tab2:
            st.subheader("سجل معدلات الإنتاجية الخاص بك")
            my_prod_query = "SELECT period as 'الفترة الزمنية', rate as 'معدل الإنتاج (%)', notes as 'ملحوظات المدير والتقييم' FROM productivity WHERE employee_id=?"
            my_prod_df = pd.read_sql_query(my_prod_query, conn, params=(st.session_state.user_id,))
            if not my_prod_df.empty:
                latest_prod = my_prod_df.iloc[-1]
                st.metric(label=f"آخر معدل إنتاج تم رصده لك ({latest_prod['الفترة الزمنية']})", value=f"{latest_prod['معدل الإنتاج (%)']}%")
                st.markdown("---")
                st.dataframe(my_prod_df, use_container_width=True)
            else:
                st.info("لم يتم رصد معدل إنتاجية لحسابك بعد.")