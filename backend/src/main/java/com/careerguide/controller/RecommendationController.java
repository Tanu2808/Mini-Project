package com.careerguide.controller;

import com.careerguide.dto.ApiDtos.*;
import com.careerguide.entity.UserInteraction;
import com.careerguide.repository.UserInteractionRepository;
import com.careerguide.service.RecommendationService;
import com.careerguide.service.SgiService;
import com.careerguide.service.UserService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@Slf4j
@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class RecommendationController {

    private final RecommendationService recommendationService;
    private final UserService userService;
    private final UserInteractionRepository userInteractionRepository;
    private final SgiService sgiService;

    // ─── Recommendation endpoints ─────────────────────────────────────────────

    @GetMapping("/recommendations")
    public ResponseEntity<List<RecommendationResponse>> getRecommendations() {
        String userId = userService.getCurrentUser().getId();
        return ResponseEntity.ok(recommendationService.getRecommendations(userId));
    }

    @PostMapping("/recommendations/refresh")
    public ResponseEntity<List<RecommendationResponse>> refreshRecommendations() {
        String userId = userService.getCurrentUser().getId();
        return ResponseEntity.ok(recommendationService.refreshRecommendations(userId));
    }

    @GetMapping("/recommendations/{jobId}/explain")
    public ResponseEntity<RecommendationResponse> explainRecommendation(@PathVariable String jobId) {
        String userId = userService.getCurrentUser().getId();
        return ResponseEntity.ok(recommendationService.explainRecommendation(userId, jobId));
    }

    // ─── Interaction logging (Task 4) ─────────────────────────────────────────

    /**
     * POST /api/interactions
     *
     * Logs a user interaction (VIEW / APPLY / COMPLETE_COURSE) with a job.
     * If interactionType == COMPLETE_COURSE, triggers an async SGI refresh
     * for the user's top-3 target jobs via SgiService.
     *
     * Request body: { jobId, interactionType, durationSeconds? }
     * Response:     { id, userId, jobId, interactionType, timestamp, sgiRefreshTriggered }
     */
    @PostMapping("/interactions")
    public ResponseEntity<InteractionResponse> logInteraction(
            @RequestBody InteractionRequest req
    ) {
        String userId = userService.getCurrentUser().getId();

        // Parse and validate interaction type
        UserInteraction.InteractionType type;
        try {
            type = UserInteraction.InteractionType.valueOf(
                    req.getInteractionType() == null ? "" : req.getInteractionType().toUpperCase()
            );
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().build();
        }

        // Persist interaction
        UserInteraction interaction = UserInteraction.builder()
                .userId(userId)
                .jobId(req.getJobId())
                .interactionType(type)
                .durationSeconds(req.getDurationSeconds())
                .build();
        UserInteraction saved = userInteractionRepository.save(interaction);

        // Trigger async SGI recomputation for COMPLETE_COURSE events
        boolean sgiRefreshed = false;
        if (type == UserInteraction.InteractionType.COMPLETE_COURSE) {
            log.info("COMPLETE_COURSE logged for user {} — triggering async SGI refresh.", userId);
            sgiService.recomputeSgiAfterCourseCompletion(userId);
            sgiRefreshed = true;
        }

        InteractionResponse response = InteractionResponse.builder()
                .id(saved.getId())
                .userId(userId)
                .jobId(saved.getJobId())
                .interactionType(saved.getInteractionType().name())
                .timestamp(saved.getTimestamp() != null ? saved.getTimestamp().toString() : "")
                .sgiRefreshTriggered(sgiRefreshed)
                .build();

        return ResponseEntity.ok(response);
    }
}
