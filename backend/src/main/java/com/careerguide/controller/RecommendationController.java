package com.careerguide.controller;

import com.careerguide.dto.ApiDtos.RecommendationResponse;
import com.careerguide.service.RecommendationService;
import com.careerguide.service.UserService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/recommendations")
@RequiredArgsConstructor
public class RecommendationController {

    private final RecommendationService recommendationService;
    private final UserService userService;

    @GetMapping
    public ResponseEntity<List<RecommendationResponse>> getRecommendations() {
        String userId = userService.getCurrentUser().getId();
        return ResponseEntity.ok(recommendationService.getRecommendations(userId));
    }

    @PostMapping("/refresh")
    public ResponseEntity<List<RecommendationResponse>> refreshRecommendations() {
        String userId = userService.getCurrentUser().getId();
        return ResponseEntity.ok(recommendationService.refreshRecommendations(userId));
    }

    @GetMapping("/{jobId}/explain")
    public ResponseEntity<RecommendationResponse> explainRecommendation(@PathVariable String jobId) {
        String userId = userService.getCurrentUser().getId();
        return ResponseEntity.ok(recommendationService.explainRecommendation(userId, jobId));
    }
}
