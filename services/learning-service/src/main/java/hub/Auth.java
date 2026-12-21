package hub;

import static org.springframework.http.HttpStatus.*;

import com.nimbusds.jose.jwk.source.ImmutableSecret;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.media.*;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.time.Instant;
import java.util.Map;
import javax.crypto.spec.SecretKeySpec;
import org.springframework.context.annotation.*;
import org.springframework.core.env.Environment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@Configuration
class Security {
  @Bean
  SecurityFilterChain apiSecurity(HttpSecurity http) throws Exception {
    return http.csrf(c -> c.disable())
        .sessionManagement(m -> m.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
        .authorizeHttpRequests(
            a ->
                a.requestMatchers(
                        "/error",
                        "/api/auth/*",
                        "/actuator/**",
                        "/swagger-ui/**",
                        "/swagger-ui.html",
                        "/v3/api-docs/**")
                    .permitAll()
                    .anyRequest()
                    .authenticated())
        .oauth2ResourceServer(o -> o.jwt(j -> {}))
        .build();
  }

  @Bean
  SecretKeySpec secret(Environment e) {
    String s = e.getRequiredProperty("JWT_SECRET");
    if (s.length() < 32) throw new IllegalStateException("JWT_SECRET needs 32+ characters");
    return new SecretKeySpec(s.getBytes(java.nio.charset.StandardCharsets.UTF_8), "HmacSHA256");
  }

  @Bean
  JwtDecoder decoder(SecretKeySpec key) {
    return NimbusJwtDecoder.withSecretKey(key).build();
  }

  @Bean
  JwtEncoder encoder(SecretKeySpec key) {
    return new NimbusJwtEncoder(new ImmutableSecret<>(key));
  }
}

@RestController
@RequestMapping("/api/auth")
class Auth {
  final JdbcTemplate db;
  final JwtEncoder jwt;
  final BCryptPasswordEncoder bcrypt = new BCryptPasswordEncoder();

  Auth(JdbcTemplate db, JwtEncoder jwt) {
    this.db = db;
    this.jwt = jwt;
  }

  record Credentials(
      @Schema(example = "AliceDemo") @Pattern(regexp = "[\\p{L}\\d_-]{2,32}") @NotNull String name,
      @Schema(
              format = "password",
              description = "至少 8 个字符，最多 72 个 UTF-8 字节",
              example = "ChangeMe123")
          @Size(min = 8, max = 72)
          @NotBlank
          String password) {
    @AssertTrue(message = "密码超过 72 字节")
    @com.fasterxml.jackson.annotation.JsonIgnore
    public boolean isWithinByteLimit() {
      return password == null
          || password.getBytes(java.nio.charset.StandardCharsets.UTF_8).length <= 72;
    }
  }

  // The default MVC validation warning includes the rejected field value.
  @ExceptionHandler(org.springframework.web.bind.MethodArgumentNotValidException.class)
  @ResponseStatus(BAD_REQUEST)
  Map<String, Object> invalidCredentials() {
    return Map.of("status", 400, "error", "Bad Request");
  }

  @Operation(summary = "注册并签发 8 小时令牌")
  @ApiResponse(responseCode = "200", description = "id、name 和 token")
  @ApiResponse(responseCode = "400", description = "请求字段或文件无效", content = @Content)
  @ApiResponse(responseCode = "409", description = "资源冲突", content = @Content)
  @PostMapping("/register")
  Map<String, Object> register(@RequestBody @Valid Credentials c) {
    if (db.update(
            "insert into users(name,hash) values (?,?) on conflict do nothing",
            c.name,
            bcrypt.encode(c.password))
        == 0) throw new ResponseStatusException(CONFLICT, "用户名已存在");
    return login(c);
  }

  @Operation(summary = "登录并获取令牌")
  @ApiResponse(responseCode = "200", description = "id、name 和 token")
  @ApiResponse(responseCode = "400", description = "请求字段或文件无效", content = @Content)
  @ApiResponse(responseCode = "401", description = "用户名或密码错误", content = @Content)
  @PostMapping("/login")
  Map<String, Object> login(@RequestBody @Valid Credentials c) {
    var rows = db.queryForList("select * from users where name=?", c.name);
    if (rows.isEmpty() || !bcrypt.matches(c.password, rows.get(0).get("hash").toString()))
      throw new ResponseStatusException(UNAUTHORIZED, "用户名或密码错误");
    var id = rows.get(0).get("id");
    var now = Instant.now();
    var claims =
        JwtClaimsSet.builder()
            .subject(id.toString())
            .issuedAt(now)
            .expiresAt(now.plusSeconds(28800))
            .build();
    var header =
        JwsHeader.with(org.springframework.security.oauth2.jose.jws.MacAlgorithm.HS256).build();
    return Map.of(
        "name",
        c.name,
        "id",
        id,
        "token",
        jwt.encode(JwtEncoderParameters.from(header, claims)).getTokenValue());
  }
}
