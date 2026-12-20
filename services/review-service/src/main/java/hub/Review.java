package hub;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.*;
import org.springframework.boot.*;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.data.jpa.repository.JpaRepository;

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

interface Exams extends JpaRepository<Exam, Long> {
  Optional<Exam> findByIdAndCourseAndStudent(long id, long course, long student);

  List<Exam> findByCourseAndStudentAndSubmittedIsNotNullOrderBySubmittedDesc(
      long course, long student);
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
