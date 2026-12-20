FROM eclipse-temurin:17-jre
WORKDIR /app
RUN mkdir /app/state && chown 10001 /app/state
COPY target/*-1.0.jar /app/service.jar
USER 10001
WORKDIR /app/state
ENTRYPOINT ["java","-Xmx512m","-jar","/app/service.jar"]
