package com.careerguide.controller;

import com.careerguide.dto.ApiDtos.*;
import com.careerguide.service.SkillExtractionService;
import com.careerguide.service.UserService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequiredArgsConstructor
public class UserController {

    private final UserService userService;
    private final SkillExtractionService skillExtractionService;

    @GetMapping("/api/users/me")
    public ResponseEntity<UserProfileResponse> getProfile() {
        return ResponseEntity.ok(userService.getProfile());
    }

    @PutMapping("/api/users/me/skills")
    public ResponseEntity<UserProfileResponse> updateSkills(@RequestBody UpdateSkillsRequest request) {
        return ResponseEntity.ok(userService.updateSkills(request));
    }

    @PostMapping("/api/skills/extract")
    public ResponseEntity<Map<String, Object>> extractSkills(@RequestBody Map<String, String> body) {
        String text = body.getOrDefault("text", "");
        List<UserSkillDto> skills = skillExtractionService.extractFromText(text);
        return ResponseEntity.ok(Map.of("skills", skills, "count", skills.size()));
    }
}
