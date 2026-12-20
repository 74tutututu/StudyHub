package hub;

import org.springframework.boot.*;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
public class Learning {
  public static void main(String[] args) {
    SpringApplication.run(Learning.class, args);
  }
}
