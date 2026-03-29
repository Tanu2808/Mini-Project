package com.careerguide.controller;

import com.careerguide.dto.ApiDtos.*;
import com.careerguide.service.UserService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/users")
@RequiredArgsConstructor
public class UserController {

    private final UserService userService;

    @GetMapping("/me")
    public ResponseEntity<UserProfileResponse> getProfile() {
        return ResponseEntity.ok(userService.getProfile());
    }

    @PutMapping("/me/skills")
    public ResponseEntity<UserProfileResponse> updateSkills(@RequestBody UpdateSkillsRequest request) {
        return ResponseEntity.ok(userService.updateSkills(request));
    }
}
