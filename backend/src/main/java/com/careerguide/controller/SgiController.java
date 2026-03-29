package com.careerguide.controller;

import com.careerguide.dto.ApiDtos.*;
import com.careerguide.service.SgiService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequiredArgsConstructor
public class SgiController {

    private final SgiService sgiService;

    @GetMapping("/api/sgi/{jobId}")
    public ResponseEntity<SgiResponse> getSgiForJob(@PathVariable String jobId) {
        return ResponseEntity.ok(sgiService.computeSgiForJob(jobId));
    }

    @GetMapping("/api/skills/gap")
    public ResponseEntity<List<GapSkillDto>> getSkillGap() {
        return ResponseEntity.ok(sgiService.getSkillGap());
    }
}
