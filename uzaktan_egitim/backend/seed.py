from database import SessionLocal, engine, Base
from models import (
    User,
    UserRole,
    Course,
    Enrollment,
    Material,
    QuestionPool,
    Exam,
    ExamQuestion,
    ExamSubmission,
)
from auth import hash_password


def get_or_create_user(db, full_name: str, email: str, password: str, role: UserRole, is_active: bool = True):
    user = db.query(User).filter(User.email == email).first()
    if user:
        return user
    user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=role,
        is_active=is_active,
    )
    db.add(user)
    db.flush()
    return user


def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Daha önce örnek dersler eklendiyse tekrar çoğaltma
        if db.query(Course).filter(Course.title == "Veri Tabanı Yönetim Sistemleri").first():
            print("Örnek veriler zaten veritabanında mevcut. Tekrar eklenmedi.")
            return

        # 1. KULLANICILAR (Müdür, Öğretmenler, Öğrenciler)
        get_or_create_user(db, "Sistem Müdürü", "mudur@okul.com", "mudur123", UserRole.director)

        t_ahmet = get_or_create_user(db, "Dr. Ahmet Yılmaz", "ahmet@okul.com", "123456", UserRole.teacher)
        t_selin = get_or_create_user(db, "Doç. Dr. Selin Kaya", "selin@okul.com", "123456", UserRole.teacher)
        t_murat = get_or_create_user(db, "Öğr. Gör. Murat Demir", "murat@okul.com", "123456", UserRole.teacher, is_active=False)

        s_caner = get_or_create_user(db, "Caner Aksoy", "caner@okul.com", "123456", UserRole.student)
        s_zeynep = get_or_create_user(db, "Zeynep Ergün", "zeynep@okul.com", "123456", UserRole.student)
        s_emre = get_or_create_user(db, "Emre Karahan", "emre@okul.com", "123456", UserRole.student)
        s_elif = get_or_create_user(db, "Elif Demirtaş", "elif@okul.com", "123456", UserRole.student)
        s_burak = get_or_create_user(db, "Burak Yıldız", "burak@okul.com", "123456", UserRole.student)

        # 2. DERSLER (3 Aktif + 1 Yayından Kaldırılmış)
        c_db = Course(
            title="Veri Tabanı Yönetim Sistemleri",
            description="İlişkisel veritabanı tasarımı, SQL sorgulama, normalizasyon (1NF-3NF), indeksleme ve işlem yönetimi.",
            teacher_id=t_ahmet.id,
            is_active=True,
        )
        c_api = Course(
            title="Python ile REST API ve Web Mimarisi",
            description="FastAPI, Pydantic veri doğrulama, SQLAlchemy ORM, JWT kimlik doğrulama ve modern frontend entegrasyonu.",
            teacher_id=t_selin.id,
            is_active=True,
        )
        c_algo = Course(
            title="Veri Yapıları ve Algoritmalar",
            description="Bağlı listeler, ağaçlar, graflar, sıralama algoritmaları ve zaman karmaşıklığı (Big-O) analizi.",
            teacher_id=t_ahmet.id,
            is_active=True,
        )
        c_sec = Course(
            title="Ağ Güvenliği ve Kriptografi",
            description="Simetrik/asimetrik şifreleme, TLS el sıkışması ve güvenlik duvarı yapılandırmaları (Taslak ders).",
            teacher_id=t_selin.id,
            is_active=False,
        )

        db.add_all([c_db, c_api, c_algo, c_sec])
        db.flush()

        # 3. ÖĞRENCİ DERS KAYITLARI
        enrollments = [
            (s_caner.id, c_db.id), (s_caner.id, c_api.id),
            (s_zeynep.id, c_db.id), (s_zeynep.id, c_api.id), (s_zeynep.id, c_algo.id),
            (s_emre.id, c_db.id), (s_emre.id, c_algo.id),
            (s_elif.id, c_db.id), (s_elif.id, c_api.id),
            (s_burak.id, c_db.id),
        ]
        for student_id, course_id in enrollments:
            db.add(Enrollment(student_id=student_id, course_id=course_id))

        # 4. HAFTALIK DERS MATERYALLERİ
        materials = [
            Material(
                course_id=c_db.id, week_number=1,
                title="İlişkisel Model ve Temel SQL (DDL / DML)",
                content_text="Bu hafta tablo kavramı, Primary Key, Foreign Key kısıtları ve CREATE / SELECT / INSERT / UPDATE / DELETE komutları işlendi.",
            ),
            Material(
                course_id=c_db.id, week_number=2,
                title="JOIN İşlemleri ve Gruplama (GROUP BY / HAVING)",
                content_text="INNER JOIN, LEFT OUTER JOIN ve RIGHT JOIN farkları; COUNT, SUM, AVG gibi kümeleme fonksiyonlarının HAVING ile kullanımı.",
            ),
            Material(
                course_id=c_db.id, week_number=3,
                title="Normalizasyon Kuralları (1NF, 2NF, 3NF)",
                content_text="Veri tekrarını (redundancy) ve güncelleme anomalilerini önlemek için fonksiyonel bağımlılık analizi ve normal form dönüşümleri.",
            ),
            Material(
                course_id=c_db.id, week_number=4,
                title="B-Tree İndeksleme ve Sorgu Optimizasyonu",
                content_text="EXPLAIN çıktısı okuma, birleşik indeks (Composite Index) sırası ve sorgu maliyeti düşürme teknikleri.",
            ),
            Material(
                course_id=c_api.id, week_number=1,
                title="HTTP Protokolü ve REST Mimari Prensipleri",
                content_text="GET, POST, PUT, PATCH, DELETE metotları, durum kodları (200, 201, 401, 403, 404) ve kaynak odaklı URI tasarımı.",
            ),
            Material(
                course_id=c_api.id, week_number=2,
                title="FastAPI, Pydantic ve SQLAlchemy ORM",
                content_text="Otomatik Swagger (/docs) üretimi, şema doğrulama ve ORM ilişkileriyle veritabanı tablolarını yönetme.",
            ),
            Material(
                course_id=c_api.id, week_number=3,
                title="JWT ile Kimlik Doğrulama ve Rol Yetkilendirme",
                content_text="Bcrypt ile şifre hashleme, Bearer token üretimi ve RBAC (Müdür / Öğretmen / Öğrenci) erişim katmanı.",
            ),
            Material(
                course_id=c_algo.id, week_number=1,
                title="Asimptotik Analiz ve Big-O Gösterimi",
                content_text="En iyi, ortalama ve en kötü durum zaman karmaşıklığı; O(1), O(log n), O(n), O(n log n) karşılaştırmaları.",
            ),
        ]
        db.add_all(materials)

        # 5. SORU HAVUZU (Rastgele 3-5 soru için her ana derste 6 soru)
        pool_questions = [
            # Veri Tabanı Havuzu
            QuestionPool(
                course_id=c_db.id,
                question_text="Aşağıdakilerden hangisi bir DDL (Data Definition Language) komutudur?",
                opt_a="SELECT", opt_b="CREATE", opt_c="INSERT", opt_d="UPDATE", correct_opt="B",
            ),
            QuestionPool(
                course_id=c_db.id,
                question_text="Sol tablodaki tüm kayıtları ve sağ tablodaki yalnızca eşleşen kayıtları getiren birleştirme hangisidir?",
                opt_a="INNER JOIN", opt_b="RIGHT JOIN", opt_c="LEFT OUTER JOIN", opt_d="CROSS JOIN", correct_opt="C",
            ),
            QuestionPool(
                course_id=c_db.id,
                question_text="Bir tabloda Primary Key (Birincil Anahtar) sütunu için hangisi daima doğrudur?",
                opt_a="NULL değer alabilir", opt_b="Tekrar eden değerler içerebilir",
                opt_c="Benzersizdir ve NULL olamaz", opt_d="Sadece metin tipinde olmalıdır", correct_opt="C",
            ),
            QuestionPool(
                course_id=c_db.id,
                question_text="GROUP BY ile gruplanmış sonuçları filtrelemek için hangi anahtar kelime kullanılır?",
                opt_a="HAVING", opt_b="ORDER BY", opt_c="DISTINCT", opt_d="LIMIT", correct_opt="A",
            ),
            QuestionPool(
                course_id=c_db.id,
                question_text="Üçüncü Normal Form (3NF) temel olarak hangi bağımlılık türünü ortadan kaldırır?",
                opt_a="Kısmi bağımlılık", opt_b="Geçişli (Transitive) bağımlılık",
                opt_c="Yabancı anahtar bağımlılığı", opt_d="Sorgu bağımlılığı", correct_opt="B",
            ),
            QuestionPool(
                course_id=c_db.id,
                question_text="Bir tablodan tüm kayıtları silerken yapıyı (şemayı) koruyan komut hangisidir?",
                opt_a="DROP TABLE", opt_b="ALTER TABLE", opt_c="TRUNCATE TABLE", opt_d="REMOVE TABLE", correct_opt="C",
            ),

            # Python REST API Havuzu
            QuestionPool(
                course_id=c_api.id,
                question_text="REST API'de yeni bir kaynak başarıyla oluşturulduğunda dönmesi önerilen HTTP durum kodu hangisidir?",
                opt_a="200 OK", opt_b="201 Created", opt_c="400 Bad Request", opt_d="403 Forbidden", correct_opt="B",
            ),
            QuestionPool(
                course_id=c_api.id,
                question_text="Kimliği doğrulanmış ancak ilgili işlem için yetkisi olmayan kullanıcıya hangi HTTP kodu dönülür?",
                opt_a="401 Unauthorized", opt_b="403 Forbidden", opt_c="404 Not Found", opt_d="500 Internal Server Error", correct_opt="B",
            ),
            QuestionPool(
                course_id=c_api.id,
                question_text="FastAPI uygulamasında gelen JSON gövdelerini doğrulamak için hangi kütüphane kullanılır?",
                opt_a="NumPy", opt_b="Pydantic", opt_c="Matplotlib", opt_d="Pytest", correct_opt="B",
            ),
            QuestionPool(
                course_id=c_api.id,
                question_text="Kısmi kaynak güncellemesi (örneğin sadece is_active alanını değiştirmek) için en uygun HTTP metodu hangisidir?",
                opt_a="GET", opt_b="POST", opt_c="PATCH", opt_d="DELETE", correct_opt="C",
            ),
            QuestionPool(
                course_id=c_api.id,
                question_text="JWT (JSON Web Token) hangi üç bölümden oluşur?",
                opt_a="Header, Payload, Signature", opt_b="Key, Value, Salt",
                opt_c="Token, Cookie, Session", opt_d="User, Role, Hash", correct_opt="A",
            ),
            QuestionPool(
                course_id=c_api.id,
                question_text="Şifreleri veritabanında güvenli saklamak için aşağıdakilerden hangisi kullanılmalıdır?",
                opt_a="Düz metin (Plain text)", opt_b="Base64 kodlama",
                opt_c="Bcrypt / Argon2 hashleme", opt_d="URL encoding", correct_opt="C",
            ),
        ]
        db.add_all(pool_questions)

        # 6. SINAVLAR VE SINAV SORULARI
        # Sınav 1: Veri Tabanı Vize (Öğrencilerin çoğu çözmüş - sonuç tablosu dolu görünecek)
        exam_db_vize = Exam(
            course_id=c_db.id,
            title="Veri Tabanı Vize Sınavı",
            duration_minutes=30,
            is_active=True,
        )
        db.add(exam_db_vize)
        db.flush()

        db.add_all([
            ExamQuestion(
                exam_id=exam_db_vize.id, points=20, correct_opt="A",
                question_text="Bir tabloyu veritabanından tamamen kaldıran SQL komutu hangisidir?",
                opt_a="DROP TABLE", opt_b="DELETE TABLE", opt_c="CLEAR TABLE", opt_d="ERASE TABLE",
            ),
            ExamQuestion(
                exam_id=exam_db_vize.id, points=20, correct_opt="D",
                question_text="Tekrarlayan satırları sorgu sonucundan çıkarmak için hangi ifade kullanılır?",
                opt_a="UNIQUE", opt_b="GROUP", opt_c="ONLY", opt_d="DISTINCT",
            ),
            ExamQuestion(
                exam_id=exam_db_vize.id, points=20, correct_opt="B",
                question_text="Bir ilişkisel tablodaki başka bir tablonun Primary Key'ine referans veren sütuna ne ad verilir?",
                opt_a="Super Key", opt_b="Foreign Key", opt_c="Candidate Key", opt_d="Index Key",
            ),
            ExamQuestion(
                exam_id=exam_db_vize.id, points=20, correct_opt="C",
                question_text="SQL'de bir tablodaki toplam satır sayısını döndüren fonksiyon hangisidir?",
                opt_a="SUM()", opt_b="TOTAL()", opt_c="COUNT()", opt_d="LEN()",
            ),
            ExamQuestion(
                exam_id=exam_db_vize.id, points=20, correct_opt="B",
                question_text="ON DELETE CASCADE kuralı ne işe yarar?",
                opt_a="Silme işlemini engeller", opt_b="Ana kayıt silinince bağlı alt kayıtları da otomatik siler",
                opt_c="Silinen verileri yedekler", opt_d="Sütunları şifreler",
            ),
        ])

        # Sınav 2: Python REST API Kısa Sınavı (Caner henüz çözmedi -> sunumda canlı çözülebilir)
        exam_api_quiz = Exam(
            course_id=c_api.id,
            title="REST API Kısa Sınavı #1",
            duration_minutes=20,
            is_active=True,
        )
        db.add(exam_api_quiz)
        db.flush()

        db.add_all([
            ExamQuestion(
                exam_id=exam_api_quiz.id, points=25, correct_opt="C",
                question_text="FastAPI'nin otomatik Swagger arayüzüne varsayılan olarak hangi adresten ulaşılır?",
                opt_a="/swagger-ui", opt_b="/api-help", opt_c="/docs", opt_d="/admin",
            ),
            ExamQuestion(
                exam_id=exam_api_quiz.id, points=25, correct_opt="A",
                question_text="Aşağıdakilerden hangisi yalnızca veri okumak için kullanılan idempotent HTTP metodudur?",
                opt_a="GET", opt_b="POST", opt_c="PATCH", opt_d="CONNECT",
            ),
            ExamQuestion(
                exam_id=exam_api_quiz.id, points=25, correct_opt="D",
                question_text="Farklı bir porttaki HTML sayfasının FastAPI'ye istek atabilmesi için hangi ara katman eklenir?",
                opt_a="SessionMiddleware", opt_b="GZipMiddleware", opt_c="HTTPSMiddleware", opt_d="CORSMiddleware",
            ),
            ExamQuestion(
                exam_id=exam_api_quiz.id, points=25, correct_opt="B",
                question_text="Veritabanında bir kullanıcının oturum açarken yanlış şifre girmesi durumunda hangi HTTP kodu dönmelidir?",
                opt_a="200", opt_b="401", opt_c="404", opt_d="503",
            ),
        ])

        # 7. ÖRNEK SINAV SONUÇLARI (Öğretmen & Öğrenci ekranları dolu görünsün)
        submissions = [
            ExamSubmission(exam_id=exam_db_vize.id, student_id=s_zeynep.id, score=100, max_score=100, correct_count=5, wrong_count=0),
            ExamSubmission(exam_id=exam_db_vize.id, student_id=s_caner.id, score=80, max_score=100, correct_count=4, wrong_count=1),
            ExamSubmission(exam_id=exam_db_vize.id, student_id=s_emre.id, score=60, max_score=100, correct_count=3, wrong_count=2),
            ExamSubmission(exam_id=exam_db_vize.id, student_id=s_elif.id, score=80, max_score=100, correct_count=4, wrong_count=1),
            ExamSubmission(exam_id=exam_db_vize.id, student_id=s_burak.id, score=40, max_score=100, correct_count=2, wrong_count=3),
            # API sınavına sadece Zeynep girmiş olsun; Caner canlı demo için girebilsin
            ExamSubmission(exam_id=exam_api_quiz.id, student_id=s_zeynep.id, score=75, max_score=100, correct_count=3, wrong_count=1),
        ]
        db.add_all(submissions)

        db.commit()
        print("Veritabanı örnek verilerle başarıyla dolduruldu!")
    except Exception as e:
        db.rollback()
        print(f"Hata oluştu: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()