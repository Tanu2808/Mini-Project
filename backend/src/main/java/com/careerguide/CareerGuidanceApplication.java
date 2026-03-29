package com.careerguide;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableAsync;

@SpringBootApplication
@EnableAsync
public class CareerGuidanceApplication {
    public static void main(String[] args) {
        SpringApplication.run(CareerGuidanceApplication.class, args);
    }
}
