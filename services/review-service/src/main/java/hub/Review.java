package hub;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.*;
import org.springframework.boot.*;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

@SpringBootApplication
public class Review {
  public static void main(String[] args) {
    SpringApplication.run(Review.class, args);
  }
}

@Entity
@Table(indexes = @Index(columnList = "course,student,id"))
class Exam {
  @Id
  @GeneratedValue(strategy = GenerationType.IDENTITY)
  Long id;

  long course, student;

  @Column(columnDefinition = "text")
  String questions;

  @Column(columnDefinition = "text")
  String answers;

  Instant submitted;
  @Version long version;
}

record SubmittedExam(Long id, Instant submitted, String questions, String answers) {}

interface Exams extends JpaRepository<Exam, Long> {
  Optional<Exam> findByIdAndCourseAndStudent(long id, long course, long student);

  @Query("""
      select new hub.SubmittedExam(e.id, e.submitted, e.questions, e.answers)
      from Exam e where e.course = ?1 and e.student = ?2 and e.submitted is not null
      order by e.submitted desc, e.id desc
      """)
  List<SubmittedExam> submitted(long course, long student);
}

@Entity
@Table(indexes = @Index(columnList = "course,student,id"))
class Chat {
  @Id
  @GeneratedValue(strategy = GenerationType.IDENTITY)
  public Long id;

  long course, student;

  @Column(columnDefinition = "text")
  public String question;

  @Column(columnDefinition = "text")
  public String answer;

  @Column(columnDefinition = "text")
  String citations;
}

interface Chats extends JpaRepository<Chat, Long> {
  List<Chat> findTop50ByCourseAndStudentOrderByIdDesc(long course, long student);
}
