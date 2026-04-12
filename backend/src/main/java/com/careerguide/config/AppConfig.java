package com.careerguide.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.scheduling.annotation.EnableAsync;
import org.springframework.web.client.RestTemplate;

/**
 * Core application configuration.
 *
 * {@code @EnableAsync} activates Spring's asynchronous method execution,
 * required by {@code SgiService#recomputeSgiAfterCourseCompletion} which
 * is annotated with {@code @Async} to avoid blocking the HTTP request thread.
 */
@Configuration
@EnableAsync
public class AppConfig {

    @Bean
    public RestTemplate restTemplate() {
        return new RestTemplate();
    }
}
