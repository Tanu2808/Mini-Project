package com.careerguide.controller;

import com.careerguide.dto.ApiDtos.QuizAnswer;
import com.careerguide.service.OnboardingService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/onboarding")
@RequiredArgsConstructor
public class OnboardingController {

    private final OnboardingService onboardingService;

    @PostMapping("/quiz")
    public ResponseEntity<Map<String, String>> submitQuiz(@RequestBody List<QuizAnswer> answers) {
        onboardingService.processQuiz(answers);
        return ResponseEntity.ok(Map.of("message", "Onboarding complete. Recommendations generated."));
    }
}
