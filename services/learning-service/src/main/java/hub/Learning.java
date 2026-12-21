package hub;

import org.springframework.boot.*;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@io.swagger.v3.oas.annotations.security.SecurityScheme(
    name = "bearerAuth",
    type = io.swagger.v3.oas.annotations.enums.SecuritySchemeType.HTTP,
    scheme = "bearer",
    bearerFormat = "JWT",
    description = "粘贴登录响应中的 token，无需 Bearer 前缀")
@SpringBootApplication
@EnableScheduling
public class Learning {
  public static void main(String[] args) {
    SpringApplication.run(Learning.class, args);
  }
}
